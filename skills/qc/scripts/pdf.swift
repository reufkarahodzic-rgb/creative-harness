// PDF reader for qc.py: prints one JSON line, {"pages": [{"w": pt, "h": pt}, ...]}, each page's size as it
// shows (its crop box, turned by its /Rotate), in points (1/72 inch). Given a folder and a width in pixels,
// it also renders every page there as page_NN.png on white, that many pixels wide.
// qc.py compiles it once into ~/.cache/qc-ocr/pdf. Exit 1 when the file isn't a PDF it can open.
import Foundation
import PDFKit
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let args = CommandLine.arguments
guard args.count >= 2, let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else { exit(1) }
if doc.isLocked { print("{\"locked\": true, \"pages\": []}"); exit(0) }
let folder = args.count >= 4 ? args[2] : nil
let width = args.count >= 4 ? Double(args[3]) ?? 1200 : 1200
var pages: [String] = []
for i in 0..<doc.pageCount {
    guard let page = doc.page(at: i) else { continue }
    let box = page.bounds(for: .cropBox)
    let turned = abs(page.rotation) % 180 == 90
    let w = Double(turned ? box.height : box.width), h = Double(turned ? box.width : box.height)
    pages.append(String(format: "{\"w\": %.2f, \"h\": %.2f}", w, h))
    guard let dir = folder, w > 0, h > 0 else { continue }
    let scale = width / w
    let pw = Int(width.rounded()), ph = Int((h * scale).rounded())
    guard let ctx = CGContext(data: nil, width: pw, height: ph, bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpaceCreateDeviceRGB(),
                              bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { continue }
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: pw, height: ph))
    ctx.scaleBy(x: CGFloat(scale), y: CGFloat(scale))
    page.draw(with: .cropBox, to: ctx)
    let out = URL(fileURLWithPath: dir).appendingPathComponent(String(format: "page_%02d.png", i + 1))
    if let img = ctx.makeImage(),
       let dest = CGImageDestinationCreateWithURL(out as CFURL, UTType.png.identifier as CFString, 1, nil) {
        CGImageDestinationAddImage(dest, img, nil)
        CGImageDestinationFinalize(dest)
    }
}
print("{\"pages\": [" + pages.joined(separator: ", ") + "]}")
