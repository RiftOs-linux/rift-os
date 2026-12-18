# Scan

Scan a page, or a stack of pages, from a USB or network scanner, and save
them as one PDF or as pictures.

## How it works

| What | Where |
|---|---|
| the scanners | `scanimage -L` (SANE); network scanners through `sane-airscan` (eSCL, WSD), USB ones through `ipp-usb` or the SANE USB backends |
| a scan | `scanimage -d DEVICE --resolution N --mode M --format=png`, the picture on standard output; the resolution and the colour word come from `scanimage -d DEVICE --help`, so a scanner is only asked what it can do |
| the pages | kept as PNG files in a temporary folder of the running app, with their resolution inside; nothing is left behind when the app closes |
| a PDF | one page per scan, the page as big as the sheet was (pixels and resolution), written beside the file and renamed when complete |
| settings | none kept: colour, resolution and format start as Color, 300 dpi and PDF |

`rift-scan --device NAME` opens with that scanner chosen (Settings uses it).

## Tests

`src/scanlogic.*` reads what SANE says and builds the command; `src/scandocument.*`
keeps and writes the pages; `src/scancontroller.*` runs `scanimage`. The tests put a
stand-in `scanimage` first in `PATH`, so no scanner is needed:

    ctest -R rift-scan

To try it for real without a scanner, enable SANE's `test` backend
(`SANE_CONFIG_DIR` with a `dll.conf` that has the line `test`) and pick
"frontend-tester virtual device".
