// Text reader for qc.py: prints every line Apple Vision reads in an image, as text<TAB>x<TAB>y<TAB>w<TAB>h
// (pixels, top-left origin). From jobs/brand-a-example-ugc-2026-11-19/tools/ocr.swift (example project), where it was tested.
// qc.py compiles it once into ~/.cache/qc-ocr/ocr.
import Foundation
import Vision
import AppKit
let url = URL(fileURLWithPath: CommandLine.arguments[1])
guard let img = NSImage(contentsOf: url), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { exit(1) }
let W = Double(cg.width), H = Double(cg.height)
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.usesLanguageCorrection = false
req.recognitionLanguages = ["sl-SI", "hr-HR", "en-US"]
req.minimumTextHeight = 0.003
try VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
for o in (req.results ?? []) {
    guard let t = o.topCandidates(1).first else { continue }
    let b = o.boundingBox
    print(String(format: "%@\t%.0f\t%.0f\t%.0f\t%.0f", t.string, b.minX * W, (1 - b.maxY) * H, b.width * W, b.height * H))
}
