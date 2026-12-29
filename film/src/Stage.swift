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
  func spray(_ t: Float, _ lava: Bool) {
    let count = (lava ? 1020 : 11600)
    for i in 0..<count {
      let d = rand(i, 0)
      let size = rand(i, 1)
      let field = rand(i, 2)
      let u = rand(i, 3)
      let j = rand(i, 4)
      let b = Int(field * (lava ? 14 : 22))
      let gust = rand(b, 295) - 0.5
      let dt =
        t - (lava ? (rand(b, 238) * 0.86 - 0.18) : (-0.018 + 0.135 * rand(b, 576) + 0.094 * gust))
        - j * 0.109
      if dt < 0 { continue }
      // Perspective projection, ballistic trajectories with air drag, three depth planes.
      let z0: Float = 0.82 + 0.43 * d
      let vz: Float = (rand(i, 7) - 0.48) * 0.24
      let x0 = gust * (lava ? 1780 : 1220)
      let px = x0 + (rand(i, 5) - 0.5) * (lava ? 150 : 173) - (lava ? 0 : 93)
      let height: Float = (lava ? 1.0 : 0.93)
      var speed: Float = 270 + 700 * u + rand(b, 99) * 300
      var gravity: Float = 2480
      var vx = (rand(b, 37) - 0.48) * 1130 + (rand(i, 6) - 0.5) * 835
      if lava {
        speed *= 0.84
        gravity = 1925
        vx *= 0.41
      } else {
        let surge: Float = expf(-8 * (gust + 0.048) * (gust + 0.048))
        speed = (193 + 825 * u + 225 * rand(b, 99)) * (0.64 + surge * 0.77)
        vx = vx * 0.56 + 510 * gust + 135
        gravity = 2860
      }
      let life: Float = 1.12 + 0.67 * size
      let drag: Float = 0.56 + 0.65 * (1 - size)
      let travel = (1 - expf(-drag * dt)) / drag
      let depth = z0 + vz * dt
      let startY = crest(px + 960) - 545.4 + (lava ? 13 : 52)
      let x: Float = 960 + (px * z0 + travel * vx) / depth
      let y: Float =
        545.4 + (startY * z0 - travel * speed * height + 0.5 * gravity * dt * dt) / depth
      if dt > life || (y > crest(x) + (d < 0.7 ? 0 : 250)) { continue }
      let fade = s((life - dt) * 5) * s((dt + 0.014) * 25)
      let vel = V2(vx * expf(-dt * drag), gravity * dt - height * speed * expf(-dt * drag))
      let angle = atan2f(vel.y, vel.x)
      let r = (0.59 + size * size * size * (lava ? 2.5 : 2.91)) / depth
      let blur = length(vel) * (lava ? 0.008 : 0.0046)
      if lava {
        let heat = s(1 - dt * 1.98 + rand(i, 9) * 0.13)
        if heat > 0.035 {
          mark(
            V2(x, y), r * 4.5 + blur, r * 4.5, angle, V4(1.45, 0.21, 0.006, 0.25 * fade * heat),
            V4(0, 0, 0, 0))
          mark(
            V2(x, y), r + blur, r, angle,
            V4(1.72, 0.12 + heat * 0.9, 0.015 + heat * heat * 0.37, heat * fade), V4(1, 0, 0, 0))
        }
      } else {
        let glint = rand(i, 11)
        let col = V4(
          0.74 + glint * 0.74, 0.91 + glint * 0.41, 0.95 + glint * 0.27, fade * (0.39 + 0.36 * size)
        )
        mark(V2(x, y), r + blur, r, angle, col, V4(2, r, glint, 0))
        if glint > 0.74 && dt < 0.60 {
          mark(
            V2(x, y), 9 * r + blur, 8 * r, angle,
            V4(0.96, 0.996, 1, 0.055 * fade * s((0.6 - dt) * 3)), V4(0, 0, 0, 0))
        }
      }
    }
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
  func birds(_ t: Float, _ end: Bool, _ daylight: Bool = false) {
    let count = end ? 7 : 5
    for i in 0..<count {
      let a = rand(i, 140)
      let d = rand(i, 141)
      let b = rand(i, 142)
      let span: Float = (end ? 12 : 9) + 14 * a
      let phase: Float = b * 6.28 + t * (10 + 4.1 * d)
      let wing: Float = mix(-0.24, sin(phase), t: s(0.29 + 0.95 * sinf(0.5 * phase * 0.47 + b * 4)))
      var x: Float
      var y: Float
      if end {
        x = 1820 - Float(i) * 90 - (144 + 28 * d) * t
        y = 146 + 116 * b - 16 * t + 11 * sinf(1.6 * t + 3 * a)
      } else if daylight {
        x = 605 - Float(i) * 81 - (185 + 7 * d) * t
        y = 395 - Float(i) * 29 + 64 * b + 18 * t
      } else {
        x = 825 + Float(i) * 69 + (116 + 24 * d) * t
        y = 318 + a * 76 + Float(i) * 6 - 39 * t
      }
      let angle: Float = 0.05 + 0.15 * sinf(t * 1.66 + Float(i))
      let alpha: Float = 0.51 + 0.31 * d
      let col = end ? V4(0.092, 0.057, 0.12, alpha) : V4(0.026, 0.073, 0.11, alpha)
      mark(V2(x, y + wing * 0.9), span, span * 0.70, angle, col, V4(4, wing, 0.65 + b * 0.25, 0))
      if end {
        let y2 = 2 * 545.4 - y
        let visible = s((1094 - y2) / 118) * s((1690 - x) / 114) * s((x - 274) / 138)
        mark(
          V2(x, y2), span, span * 0.70, -angle, V4(0.23, 0.15, 0.28, alpha * 0.45 * visible),
          V4(4, -wing, 0.65 + b * 0.25, 1))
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
    case 1: birds(t, false)
    case 2: spray(t, true)
    case 3: spray(t, false)
    case 4: shafts(t, 850, 54)
    case 8: shafts(t, 130, 19)
    case 16: birds(t, false, true)
    case 17: drops(t)
    case 21, 24: shafts(t, 180, 82)
    case 34: shafts(t, 39, 103)
    case 36: birds(t, true)
    default: break
    }
  }
}
func mix(_ a: Float, _ b: Float, t: Float) -> Float { a + (b - a) * t }
extension SIMD4 where Scalar == Float {
  init(_ p: V2, _ u: Float, _ v: Float) { self.init(p.x, p.y, u, v) }
}
