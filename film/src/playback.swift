// Read every sample with the Apple media frameworks and check the media clocks.
// No window, microphone, volume change or sound output.
import AVFoundation
import CoreMedia
import CoreVideo
import Foundation

enum CheckFailed: Error { case metadata, clock, decode, silence }
@main struct AppleReadback {
  static func main() async throws {
    for path in CommandLine.arguments.dropFirst() {
      let url = URL(fileURLWithPath: path)
      let asset = AVURLAsset(url: url)
      let duration = try await asset.load(.duration)
      let playable = try await asset.load(.isPlayable)
      let video = try await asset.loadTracks(withMediaType: .video)
      let audio = try await asset.loadTracks(withMediaType: .audio)
      guard playable, video.count == 1, audio.count == 1,
        abs(duration.seconds - 24) < 0.0001
      else { throw CheckFailed.metadata }
      let pixels = try await video[0].load(.naturalSize)
      let rate = try await video[0].load(.nominalFrameRate)
      guard pixels.width == 1920, pixels.height == 1080, rate == 24 else {
        throw CheckFailed.metadata
      }
      let reader = try AVAssetReader(asset: asset)
      let frames = AVAssetReaderTrackOutput(
        track: video[0],
        outputSettings: [
          kCVPixelBufferPixelFormatTypeKey as String:
            kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange
        ])
      let samples = AVAssetReaderTrackOutput(
        track: audio[0],
        outputSettings: [
          AVFormatIDKey: kAudioFormatLinearPCM, AVLinearPCMBitDepthKey: 16,
          AVLinearPCMIsFloatKey: false,
          AVLinearPCMIsNonInterleaved: false, AVLinearPCMIsBigEndianKey: false,
        ])
      frames.alwaysCopiesSampleData = false
      samples.alwaysCopiesSampleData = false
      reader.add(frames)
      reader.add(samples)
      var frame = 0
      var sample = 0
      guard reader.startReading() else { throw reader.error ?? CheckFailed.decode }
      while let b = frames.copyNextSampleBuffer() {
        guard let px = CMSampleBufferGetImageBuffer(b), CVPixelBufferGetWidth(px) == 1920,
          CVPixelBufferGetHeight(px) == 1080
        else { throw CheckFailed.decode }
        let t = CMSampleBufferGetPresentationTimeStamp(b)
        guard abs(t.seconds - Double(frame) / 24) < 0.00001 else { throw CheckFailed.clock }
        frame += 1
      }
      while let b = samples.copyNextSampleBuffer() {
        guard let block = CMSampleBufferGetDataBuffer(b),
          CMBlockBufferGetDataLength(block) > 0
        else { throw CheckFailed.silence }
        sample += CMSampleBufferGetNumSamples(b)
      }
      print(
        url.lastPathComponent, "Apple AVFoundation playable", duration.seconds, "s", frame,
        "video frames", sample, "sample pairs")
      guard reader.status == .completed, frame == 576, abs(sample - 1_152_000) <= 1024 else {
        throw reader.error ?? CheckFailed.decode
      }
    }
  }
}
