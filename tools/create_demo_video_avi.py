import math
import struct
import wave
from io import BytesIO
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
OUT = DEMO / "output" / "santhosh_Travel_Reimbursement_Agent_Demo_With_Audio_Architecture_TechStack_Flow.avi"
FPS = 5
WIDTH = 1280
HEIGHT = 720


SCENES = [
    ("story-title.jpg", 8),
    ("story-architecture.jpg", 14),
    ("story-tech.jpg", 14),
    ("story-flow.jpg", 15),
    ("santhosh-live-home.jpg", 11),
    ("santhosh-live-evaluated.jpg", 14),
    ("story-audit.jpg", 13),
    ("santhosh-live-policy-qa.jpg", 13),
    ("story-closing.jpg", 14),
]


def fourcc(value):
    return value.encode("ascii")


def pad_even(data):
    return data + (b"\0" if len(data) % 2 else b"")


def riff_chunk(name, data):
    return fourcc(name) + struct.pack("<I", len(data)) + pad_even(data)


def list_chunk(kind, data):
    body = fourcc(kind) + data
    return fourcc("LIST") + struct.pack("<I", len(body)) + pad_even(body)


def validate_jpeg(path):
    data = path.read_bytes()
    if data[:2] != b"\xff\xd8":
        raise ValueError(f"Expected JPEG frame: {path}")
    return data


def load_audio():
    wav_path = DEMO / "voiceover.wav"
    with wave.open(str(wav_path), "rb") as wav:
        channels = wav.getnchannels()
        sample_rate = wav.getframerate()
        sampwidth = wav.getsampwidth()
        if sampwidth != 2:
            raise ValueError("voiceover.wav must be 16-bit PCM")
        pcm = wav.readframes(wav.getnframes())
    block_align = channels * sampwidth
    byte_rate = sample_rate * block_align
    return {
        "pcm": pcm,
        "channels": channels,
        "sample_rate": sample_rate,
        "sampwidth": sampwidth,
        "block_align": block_align,
        "byte_rate": byte_rate,
    }


def build_frame_sequence():
    frames = []
    for image_name, seconds in SCENES:
        image = validate_jpeg(DEMO / image_name)
        for _ in range(round(seconds * FPS)):
            frames.append(image)
    return frames


def avih(total_frames, max_video_size, audio):
    microseconds_per_frame = round(1_000_000 / FPS)
    max_bytes_per_sec = (max_video_size * FPS) + audio["byte_rate"]
    flags = 0x10
    return struct.pack(
        "<IIIIIIIIII4I",
        microseconds_per_frame,
        max_bytes_per_sec,
        0,
        flags,
        total_frames,
        0,
        2,
        max_video_size,
        WIDTH,
        HEIGHT,
        0,
        0,
        0,
        0,
    )


def stream_header(fcc_type, handler, scale, rate, length, suggested_size, sample_size, width=0, height=0):
    return struct.pack(
        "<4s4sIHHIIIIIIIIiiii",
        fourcc(fcc_type),
        fourcc(handler),
        0,
        0,
        0,
        0,
        scale,
        rate,
        0,
        length,
        suggested_size,
        0xFFFFFFFF,
        sample_size,
        0,
        0,
        width,
        height,
    )


def bitmap_info(max_video_size):
    return struct.pack(
        "<IiiHH4sIiiII",
        40,
        WIDTH,
        HEIGHT,
        1,
        24,
        fourcc("MJPG"),
        max_video_size,
        0,
        0,
        0,
        0,
    )


def wave_format(audio):
    return struct.pack(
        "<HHIIHH",
        1,
        audio["channels"],
        audio["sample_rate"],
        audio["byte_rate"],
        audio["block_align"],
        audio["sampwidth"] * 8,
    )


def build_hdrl(total_frames, max_video_size, audio, audio_length_samples):
    video_strl = list_chunk(
        "strl",
        riff_chunk("strh", stream_header("vids", "MJPG", 1, FPS, total_frames, max_video_size, 0, WIDTH, HEIGHT))
        + riff_chunk("strf", bitmap_info(max_video_size)),
    )
    audio_strl = list_chunk(
        "strl",
        riff_chunk(
            "strh",
            stream_header(
                "auds",
                "\0\0\0\0",
                audio["block_align"],
                audio["byte_rate"],
                audio_length_samples,
                audio["byte_rate"],
                audio["block_align"],
            ),
        )
        + riff_chunk("strf", wave_format(audio)),
    )
    return list_chunk("hdrl", riff_chunk("avih", avih(total_frames, max_video_size, audio)) + video_strl + audio_strl)


def write_chunk(buf, chunk_id, payload, idx, flags):
    offset = buf.tell()
    buf.write(fourcc(chunk_id))
    buf.write(struct.pack("<I", len(payload)))
    buf.write(payload)
    if len(payload) % 2:
        buf.write(b"\0")
    idx.append((chunk_id, flags, offset, len(payload)))


def build_movi(frames, audio):
    movi = BytesIO()
    index = []
    total_video_seconds = len(frames) / FPS
    required_audio_bytes = math.ceil(total_video_seconds * audio["byte_rate"])
    required_audio_bytes -= required_audio_bytes % audio["block_align"]
    pcm = audio["pcm"][:required_audio_bytes]
    if len(pcm) < required_audio_bytes:
        pcm += b"\0" * (required_audio_bytes - len(pcm))

    audio_pos = 0
    for frame_index, image in enumerate(frames):
        write_chunk(movi, "00dc", image, index, 0x10)
        target_audio_pos = round(((frame_index + 1) / FPS) * audio["byte_rate"])
        target_audio_pos -= target_audio_pos % audio["block_align"]
        audio_payload = pcm[audio_pos:target_audio_pos]
        audio_pos = target_audio_pos
        if audio_payload:
            write_chunk(movi, "01wb", audio_payload, index, 0)

    return movi.getvalue(), index, len(pcm) // audio["block_align"]


def build_idx1(index):
    body = BytesIO()
    for chunk_id, flags, offset, size in index:
        body.write(fourcc(chunk_id))
        body.write(struct.pack("<III", flags, offset, size))
    return riff_chunk("idx1", body.getvalue())


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames = build_frame_sequence()
    audio = load_audio()
    max_video_size = max(len(frame) for frame in frames)
    movi_data, index, audio_length_samples = build_movi(frames, audio)
    hdrl = build_hdrl(len(frames), max_video_size, audio, audio_length_samples)
    movi = list_chunk("movi", movi_data)
    idx1 = build_idx1(index)
    avi_body = fourcc("AVI ") + hdrl + movi + idx1
    OUT.write_bytes(fourcc("RIFF") + struct.pack("<I", len(avi_body)) + avi_body)
    print(OUT)
    print({"frames": len(frames), "fps": FPS, "seconds": round(len(frames) / FPS, 2), "bytes": OUT.stat().st_size})


if __name__ == "__main__":
    main()
