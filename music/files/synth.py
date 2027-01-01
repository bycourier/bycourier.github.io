"""Renders the MIDI file of "Dom Afonso Goes Home" to audio with a simple piano-like tone made from sine partials.

Usage: python3 synth.py dom_afonso_goes_home.midi dom_afonso_goes_home.wav
"""
import sys
import wave

import mido
import numpy as np

RATE = 32000
# Fermatas, as (first beat, last beat, stretch), counted in quarter notes from the start of the piece.
FERMATAS = [(14.0, 16.0, 2.0), (50.5, 52.0, 2.2), (84.0, 86.0, 2.6)]


# Collects tempo changes and notes from the file as (beat, ...) tuples, beats counted in quarter notes.
def read_events(path):
    mid = mido.MidiFile(path)
    tempos, notes = [], []
    for track in mid.tracks:
        tick, sounding = 0, {}
        for msg in track:
            tick += msg.time
            beat = tick / mid.ticks_per_beat
            if msg.type == 'set_tempo':
                tempos.append((beat, msg.tempo / 1e6))
            elif msg.type == 'note_on' and msg.velocity > 0:
                sounding[msg.note] = (beat, msg.velocity)
            elif msg.type in ('note_off', 'note_on') and msg.note in sounding:
                start, vel = sounding.pop(msg.note)
                notes.append((start, beat, msg.note, vel))
    return sorted(tempos), sorted(notes)


# Returns a function that turns a beat position into seconds, following the tempo map and the fermatas.
def clock(tempos, last_beat):
    step = 1 / 64
    grid = np.arange(0, last_beat + step, step)
    seconds_per_beat = np.zeros_like(grid)
    for i, b in enumerate(grid):
        spb = [t for start, t in tempos if start <= b + 1e-9][-1]
        for first, last, stretch in FERMATAS:
            if first <= b < last:
                spb *= stretch
        seconds_per_beat[i] = spb
    times = np.concatenate([[0.0], np.cumsum(seconds_per_beat[:-1] * step)])
    return lambda beat: float(np.interp(beat, grid, times))


# Makes one note: decaying partials with a short attack, a pitch-dependent decay and a quick release.
def tone(freq, held, velocity):
    tail = 0.35
    n = int((held + tail) * RATE)
    t = np.arange(n) / RATE
    decay = 2.2 * (220.0 / freq) ** 0.45
    out = np.zeros(n)
    for k in range(1, 9):
        f = freq * k * (1 + 0.0004 * k * k)
        if f > RATE / 2.2:
            break
        amp = 1.0 / k ** 1.5
        out += amp * np.exp(-t * (1.0 + 0.55 * k) / decay) * np.sin(2 * np.pi * f * t)
    env = np.minimum(1.0, t / 0.006)
    release = np.where(t > held, np.exp(-(t - held) / 0.07), 1.0)
    return out * env * release * (velocity / 127) ** 1.6


# Renders all notes, adds a light room echo, and writes a 16-bit mono WAV file.
def main(src, dst):
    tempos, notes = read_events(src)
    last = max(n[1] for n in notes)
    at = clock(tempos, last + 1)
    total = at(last) + 1.0
    audio = np.zeros(int(total * RATE))
    for start, end, pitch, vel in notes:
        t0, t1 = at(start), at(end)
        note = tone(440.0 * 2 ** ((pitch - 69) / 12), max(t1 - t0, 0.03), vel)
        i = int(t0 * RATE)
        audio[i:i + len(note)] += note[:len(audio) - i]
    wet = np.zeros_like(audio)
    for delay, gain in ((0.031, 0.22), (0.047, 0.17), (0.071, 0.13), (0.113, 0.09), (0.173, 0.06)):
        d = int(delay * RATE)
        wet[d:] += gain * audio[:-d]
    audio = audio + wet
    audio = np.tanh(audio / (np.max(np.abs(audio)) * 0.9)) * 0.92
    with wave.open(dst, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((audio * 32767).astype(np.int16).tobytes())
    print('notes', len(notes), 'seconds', round(total, 1))


main(sys.argv[1], sys.argv[2])
