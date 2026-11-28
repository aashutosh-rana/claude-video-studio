import AppKit
import AVFoundation
import CoreImage
import Vision

func fail(_ msg: String) -> Never {
    FileHandle.standardError.write((msg + "\n").data(using: .utf8)!)
    exit(1)
}

let args = CommandLine.arguments
guard args.count >= 4 else {
    fail("usage: vision segment <video> <out-dir> | vision faces <video> <out.json> [every-n-frames]")
}
let mode = args[1]
let url = URL(fileURLWithPath: args[2])
let asset = AVURLAsset(url: url)
guard let track = asset.tracks(withMediaType: .video).first else { fail("no video track") }
guard let reader = try? AVAssetReader(asset: asset) else { fail("cannot read video") }
let output = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
reader.add(output)
reader.startReading()

let context = CIContext()
var index = 0

if mode == "segment" {
    let outDir = URL(fileURLWithPath: args[3])
    try? FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)
    let request = VNGeneratePersonSegmentationRequest()
    request.qualityLevel = .balanced
    request.outputPixelFormat = kCVPixelFormatType_OneComponent8
    while let sample = output.copyNextSampleBuffer() {
        guard let buffer = CMSampleBufferGetImageBuffer(sample) else { continue }
        let handler = VNImageRequestHandler(cvPixelBuffer: buffer, options: [:])
        try? handler.perform([request])
        if let mask = request.results?.first?.pixelBuffer {
            let image = CIImage(cvPixelBuffer: mask)
            if let cg = context.createCGImage(image, from: image.extent) {
                let rep = NSBitmapImageRep(cgImage: cg)
                if let png = rep.representation(using: .png, properties: [:]) {
                    try? png.write(to: outDir.appendingPathComponent(String(format: "m_%05d.png", index)))
                }
            }
        }
        index += 1
    }
    print(index)
} else if mode == "faces" {
    let every = args.count > 4 ? Int(args[4]) ?? 3 : 3
    let fps = track.nominalFrameRate > 0 ? Double(track.nominalFrameRate) : 30.0
    var rows: [[String: Double]] = []
    while let sample = output.copyNextSampleBuffer() {
        defer { index += 1 }
        if index % every != 0 { continue }
        guard let buffer = CMSampleBufferGetImageBuffer(sample) else { continue }
        let request = VNDetectFaceRectanglesRequest()
        let handler = VNImageRequestHandler(cvPixelBuffer: buffer, options: [:])
        try? handler.perform([request])
        let faces = (request.results ?? []).sorted { $0.boundingBox.width * $0.boundingBox.height > $1.boundingBox.width * $1.boundingBox.height }
        if let f = faces.first {
            let b = f.boundingBox
            rows.append(["t": Double(index) / fps, "x": b.midX, "y": 1 - b.midY, "w": b.width, "h": b.height])
        }
    }
    let data = try JSONSerialization.data(withJSONObject: ["fps": fps, "frames": index, "faces": rows])
    try data.write(to: URL(fileURLWithPath: args[3]))
    print(rows.count)
} else {
    fail("unknown mode \(mode)")
}
