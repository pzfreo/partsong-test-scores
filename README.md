# partsong-test-scores

Ten choral scores (SATB and SSA, all with keyboard) for testing partsong.app OMR.
For each score there is the source PDF, the source MusicXML (`.mxl`, the ground truth) and a
`photos/` folder for phone photos of the printed pages.

## Layout

```
scores/04-faure-cantique-satb/
  score.pdf        # print this, then photograph it
  score.mxl        # ground truth
  SOURCE.txt       # CPDL number, editor, licence
  photos/page-01.jpg ...
```

## Simulated photos

`./simulate_photos.py` (needs [uv](https://docs.astral.sh/uv/)) renders every page as a phone
photo into `scores/*/sim/<level>/`: `clean` (flat render, the baseline), `good` and `careless`.
`--only curl` (or `tilt`, `light`, `shadow`, `blur`, `noise`) applies one effect on its own.
The images are not committed: the same command makes the same ones again.

These are approximations. Photograph a few printed pages into `photos/` to check that they
fail in the same way, and remove location data before committing any.

## The set

| # | Piece | Voicing | Accompaniment | Pages | Why it's here |
|---|---|---|---|---|---|
| 01 | Handel – Hallelujah | SATB | Piano reduction | 13 | Long, busy; opens with piano alone |
| 02 | Mozart – Ave verum corpus | SATB | Piano reduction | 2 | Easy baseline |
| 03 | Bach – Jesu, joy of man's desiring | SATB | Piano | 6 | 8-bar piano intro, choir comes and goes |
| 04 | Fauré – Cantique de Jean Racine | SATB + SA/TB divisi | Organ/piano | 8 | Most varied system layout |
| 05 | Adam – O Holy Night | Solo + SATB | Piano | 6 | Solo first, choir added later |
| 06 | Fauré – Cantique (SSA arr.) | SSA on 2 staves | Keyboard | 6 | Same music as 04, different voicing |
| 07 | Elgar – The Snow | SSA | Piano + 2 violins | 11 | 7 staves, extra instruments |
| 08 | MacDowell – To a Wild Rose (SSA arr.) | SSA | Piano | 4 | 8-bar piano intro; piano as two separate parts in the XML |
| 09 | Holst – Dirge and Hymeneal | SSA | Piano | 12 | Piano intro, extra staves later |
| 10 | Schubert – Ständchen | Alto solo + SSAA | Piano | 11 | Stretch case: 7 staves |

The full details are in `manifest.tsv`.

## Licences

Every score here can be shared publicly. Each edition is either public domain (05, 08) or under
the [CPDL licence](https://www.cpdl.org/wiki/index.php/ChoralWiki:CPDL), which allows
copying and redistribution as long as the editor and CPDL are credited. The credits are in each
folder's `SOURCE.txt` and in `manifest.tsv`. Keep them if you copy the files elsewhere.
All the composers died more than 70 years ago.

Source: Choral Public Domain Library, https://www.cpdl.org
