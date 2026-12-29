import AVFoundation
import CoreVideo
import Foundation
import QuartzCore

let file = URL(fileURLWithPath: CommandLine.arguments[1])
let item = AVPlayerItem(url: file)
let pixels = AVPlayerItemVideoOutput(pixelBufferAttributes: [
  kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA
])
item.add(pixels)
let player = AVPlayer(playerItem: item)
player.isMuted = true
player.automaticallyWaitsToMinimizeStalling = true
let began = CACurrentMediaTime()
var ticks = [Int]()
var decoded = Set<Int>()
var sent = Double(0)
player.play()
while CACurrentMediaTime() - began < 34 {
  RunLoop.main.run(until: Date().addingTimeInterval(0.005))
  let time = player.currentTime()
  let t = time.seconds
  if !t.isFinite { continue }
  var display = CMTime.invalid
  if pixels.hasNewPixelBuffer(forItemTime: time),
    let image = pixels.copyPixelBuffer(forItemTime: time, itemTimeForDisplay: &display)
  {
    precondition(CVPixelBufferGetWidth(image) == 1920 && CVPixelBufferGetHeight(image) == 1080)
    if display.seconds.isFinite { decoded.insert(Int((display.seconds * 24).rounded())) }
  }
  if t >= sent && player.rate > 0 {
    ticks.append(Int(t.rounded()))
    sent += 1
  }
  if t >= 23.999 && player.rate == 0 { break }
  if player.status == .failed || item.status == .failed { break }
}
let final = player.currentTime().seconds
let ready = item.status == .readyToPlay
player.pause()
print(
  file.lastPathComponent, "AVPlayer muted real-time check", "ready:", ready, "end:", final,
  "s; distinct video samples retrieved:", decoded.count, "of 576; play clock:", ticks)
if !ready || final < 23.995 || ticks.count < 23 || decoded.count < 500 { exit(1) }
