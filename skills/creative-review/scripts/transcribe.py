"""Transcribe a render's speech with word times, using only Whisper models already on this Mac.

Run with the Python that has faster-whisper installed, for example:
  ~/.cache/watch/whisperx-venv/bin/python transcribe.py <file> --out <dir> [--lang sl]
Writes transcript.md and words.json to --out. Never downloads a model.
"""
import argparse
import json
import os
import sys

HUB = os.path.expanduser("~/.cache/huggingface/hub")
PREFERENCE = ["large-v3", "large-v3-turbo", "turbo", "medium", "small", "base"]


def cached_model():
    for size in PREFERENCE:
        if os.path.isdir(os.path.join(HUB, "models--Systran--faster-whisper-" + size)):
            return size
    return None


def stamp(t):
    return "%d:%05.2f" % (int(t // 60), t % 60)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--lang", default=None, help="language code, for example sl or en; detected when left out")
    args = ap.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is not installed in this Python; run this with the watch skill's environment.")
    size = cached_model()
    if not size:
        sys.exit("No faster-whisper model is cached in %s; not downloading one." % HUB)

    model = WhisperModel(size, device="cpu", compute_type="int8", local_files_only=True)
    segments, info = model.transcribe(args.file, language=args.lang, word_timestamps=True, vad_filter=True)

    words, lines = [], []
    for seg in segments:
        lines.append("- %s–%s %s" % (stamp(seg.start), stamp(seg.end), seg.text.strip()))
        for w in seg.words or []:
            words.append({"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 2)})

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "words.json"), "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, indent=1)
    with open(os.path.join(args.out, "transcript.md"), "w", encoding="utf-8") as f:
        f.write("# Transcript: %s\n\nModel: faster-whisper %s · language: %s (%.0f%%)\n\n" % (
            os.path.basename(args.file), size, info.language, info.language_probability * 100))
        f.write("\n".join(lines) + "\n" if lines else "No speech found.\n")
    print("%s: %d words, model %s, language %s" % (args.out, len(words), size, info.language))


if __name__ == "__main__":
    main()
