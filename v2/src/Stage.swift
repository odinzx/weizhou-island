import Foundation
import simd

typealias V2 = SIMD2<Float>
typealias V3 = SIMD3<Float>
typealias V4 = SIMD4<Float>
struct Vertex {
  var pos: V4
  var col: V4
  var item: V4
}
private func s(_ x: Float) -> Float { max(0, min(1, x)) }
private func rand(_ i: Int, _ j: Int) -> Float {
  var b =
    UInt32(truncatingIfNeeded: i) &* 741_103_597 &+ UInt32(truncatingIfNeeded: j) &* 19_990_321
    &+ 1_218_569
  b = (b ^ (b >> 16)) &* 0x7feb_352d
  b = (b ^ (b >> 15)) &* 0x846c_a68b
  return Float(b ^ (b >> 16)) * 2.328306437e-10
}
final class Stage {
  var mesh = [Vertex]()
  var pin = V4(0.5, 0.5, 0.1, 1)
  let screen = V2(1920, 1080)
  func view(_ xy: V2) -> V2 {
    let u = xy / screen - V2(pin.x, pin.y)
    return (u * pin.w + V2(0.5, 0.505)) * screen
  }
  func crest(_ x: Float) -> Float {
    545.4 + pin.z / pin.w * 1080 * powf((x - 960) / 960, 2)
  }
  func mark(_ xy: V2, _ rx: Float, _ ry: Float, _ angle: Float, _ color: V4, _ params: V4) {
    if xy.x < -200 || xy.x > 2120 || xy.y < -200 || xy.y > 1280 || color.w < 0.001 { return }
    let du = V2(cosf(angle), sinf(angle)) * rx
    let dv = V2(-sinf(angle), cosf(angle)) * ry
    let a = Vertex(pos: V4(xy - du - dv, -1, -1), col: color, item: params)
    let b = Vertex(pos: V4(xy + du - dv, 1, -1), col: color, item: params)
    let c = Vertex(pos: V4(xy - du + dv, -1, 1), col: color, item: params)
    let d = Vertex(pos: V4(xy + du + dv, 1, 1), col: color, item: params)
    mesh.append(a)
    mesh.append(b)
    mesh.append(c)
    mesh.append(c)
    mesh.append(b)
    mesh.append(d)
  }
  func shafts(_ t: Float, _ amount: Int, _ speed: Float) {
    for i in 0..<amount {
      let d = rand(i, 21)
      let x = rand(i, 22) * 1960 - 20 + (9 + 17 * d) * t
      let y = 1220 * rand(i, 23) - (d * 0.73 + 0.27) * speed * t
      let r = 0.8 + powf(d, 5) * 3.6
      let c = V4(0.9, 1.1, 1.3, 0.16 + 0.22 * rand(i, 24) + 0.11 * sinf(t * 5 + Float(i)))
      mark(V2(x, y), r, r, 0, c, V4(0, 0, 0, 0))
    }
  }
  // Sickle-shaped silhouettes, shutter sampled across a wing stroke.
  func birds(_ t: Float, _ daylight: Bool = false) {
    let count = daylight ? 6 : 3
    for i in 0..<count {
      let a = rand(i, 140)
      let d = rand(i, 141)
      let b = rand(i, 142)
      let span: Float = (daylight ? 7 : 8) + 9 * a
      let times = 5
      for k in 0..<times {
        let ts = t + Float(k - 2) * 0.0043
        let phase: Float = b * 6.28 + ts * (11.1 + 5.1 * d)
        let wing: Float = mix(-0.26, sin(phase), t: s(0.30 + 0.94 * sinf(phase * 0.18 + b * 4)))
        var x: Float
        var y: Float
        if daylight {
          x = 594 - Float(i) * 64 - (193 + 7 * d) * ts
          y = 411 - Float(i) * 18 + 56 * b - 21 * ts
        } else {
          // Staggered flock, never touches the lighthouse.
          x = 486 - Float(i) * 54 + (317 + 17 * d) * ts
          y = 301 + a * 36 + Float(i) * 9 - 41 * ts + 12 * sinf(ts * 1.4 + 3 * b)
        }
        let angle: Float = 0.04 + 0.14 * sinf(ts * 1.74 + Float(i))
        let alpha: Float = 0.23 + 0.11 * d
        let col = daylight ? V4(0.09, 0.091, 0.10, alpha) : V4(0.089, 0.035, 0.033, alpha)
        mark(V2(x, y + wing * 0.9), span, span * 0.70, angle, col, V4(4, wing, 0.65 + b * 0.25, 0))
      }
    }
  }
  func drops(_ t: Float) {
    for i in 0..<57 {
      let x: Float = [0.105, 0.76, 0.846, 0.905, 0.92][i % 5]
      let age: Float = (rand(i, 11) + t * 1.16).truncatingRemainder(dividingBy: 1)
      let pos = view(V2(1920 * x + rand(i, 16) * 8, 48 + 1360 * age * age))
      let r = 0.6 + rand(i, 19) * 1.15
      mark(pos, r + age * 9, r, 1.55, V4(1.1, 0.97, 0.82, 0.7), V4(2, r, 0.8, 0))
    }
  }
  func generate(_ n: Int, _ t: Float, _ v: Float, _ a: V4) {
    pin = a
    mesh.removeAll(keepingCapacity: true)
    switch n {
    case 1: birds(t)
    case 4: shafts(t, 640, 61)
    case 16: birds(t, true)
    case 17: drops(t)
    case 21, 24: shafts(t, 150, 78)
    case 30: shafts(t, 51, 44)
    default: break
    }
  }
}
func mix(_ a: Float, _ b: Float, t: Float) -> Float { a + (b - a) * t }
extension SIMD4 where Scalar == Float {
  init(_ p: V2, _ u: Float, _ v: Float) { self.init(p.x, p.y, u, v) }
}
