# Dyatlov Pass reel: sources and pipeline

Archival images (Wikimedia Commons):
- File:Dyatlov Pass incident 02.jpg: search team at the tent, 26 Feb 1959 (public domain)
- File:Фото членов тургруппы Игоря Дятлова.jpg: memorial with portraits of the nine (licence: check the Commons file page)
- File:Dyatlov.Volume 1.Original cover.jpg: original criminal case file cover, 1959 (public domain)
- File:Dyatlov.Volume 1.Page 384.jpg: decision closing the case, 28 May 1959 (public domain)

The avalanche scene is an illustration and is labelled as one on screen.
The study cited is Gaume & Puzrin, Communications Earth & Environment, 2021.
Music and sound effects were synthesised in sound.py, so there are no third-party audio rights.

Pipeline: asr.py (word timings) → sound.py (voice cleanup, music, sound effects, mix) → comp.py (frames and subtitles, encode).
