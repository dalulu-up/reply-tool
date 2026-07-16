import Foundation
import Vision
import CoreImage

let args = CommandLine.arguments
guard args.count > 1 else { exit(1) }

let url = URL(fileURLWithPath: args[1])
guard let data = try? Data(contentsOf: url), let image = CIImage(data: data) else { exit(1) }

let semaphore = DispatchSemaphore(value: 0)
let request = VNRecognizeTextRequest { req, _ in
    defer { semaphore.signal() }
    guard let results = req.results as? [VNRecognizedTextObservation] else { return }
    for obs in results {
        if let top = obs.topCandidates(1).first { print(top.string) }
    }
}
request.recognitionLevel = .accurate
request.recognitionLanguages = ["zh-Hans", "zh-Hant", "en-US"]
request.usesLanguageCorrection = true

try? VNImageRequestHandler(ciImage: image).perform([request])
semaphore.wait()
