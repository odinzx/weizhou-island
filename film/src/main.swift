import CoreGraphics
import CoreText
// Offline 24 fps film. Working space is display-referred RGB, full float accumulation.
// Run from the film folder. The renderer streams BGRA to the encoder; no screen capture.
import Foundation
import ImageIO
import MetalKit
import simd

let base = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let dev = MTLCreateSystemDefaultDevice()!
let queue = dev.makeCommandQueue()!
let loader = MTKTextureLoader(device: dev)
let shader = try String(contentsOf: base.appendingPathComponent("src/tide.metal"), encoding: .utf8)
let lensShader = try String(
  contentsOf: base.appendingPathComponent("src/lenses.metal"), encoding: .utf8)
let lib = try dev.makeLibrary(
  source: shader.replacingOccurrences(of: "// LENS_GEOMETRY", with: lensShader), options: nil)
func compute(_ label: String) throws -> MTLComputePipelineState {
  try dev.makeComputePipelineState(function: lib.makeFunction(name: label)!)
}
let scene = try compute("scene")
let finish = try compute("finish")
func pipeline() throws -> MTLRenderPipelineState {
  let d = MTLRenderPipelineDescriptor()
  d.vertexFunction = lib.makeFunction(name: "vertexMain")
  d.fragmentFunction = lib.makeFunction(name: "sprite")
  let a = d.colorAttachments[0]!
  a.pixelFormat = .rgba16Float
  a.isBlendingEnabled = true
  a.sourceRGBBlendFactor = .sourceAlpha
  a.destinationRGBBlendFactor = .oneMinusSourceAlpha
  a.sourceAlphaBlendFactor = .one
  a.destinationAlphaBlendFactor = .oneMinusSourceAlpha
  return try dev.makeRenderPipelineState(descriptor: d)
}
let sprites = try pipeline()
func tex(
  _ w: Int, _ h: Int, _ fmt: MTLPixelFormat, _ use: MTLTextureUsage, _ storage: MTLStorageMode
) -> MTLTexture {
  let d = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: fmt, width: w, height: h, mipmapped: false)
  d.usage = use
  d.storageMode = storage
  return dev.makeTexture(descriptor: d)!
}
func load(_ path: String) throws -> MTLTexture {
  try loader.newTexture(
    URL: base.appendingPathComponent(path),
    options: [
      .SRGB: false, .origin: MTKTextureLoader.Origin.topLeft,
      .textureUsage: MTLTextureUsage.shaderRead.rawValue,
    ])
}
// Keep Cycles coverage and colour premultiplied when sampling between pixels.
func alphaPlate(_ series: String, _ step: Int) throws -> MTLTexture {
  let file = base.appendingPathComponent(series + String(format: "/%03d.png", step))
  guard let source = CGImageSourceCreateWithURL(file as CFURL, nil),
    let im = CGImageSourceCreateImageAtIndex(source, 0, nil)
  else {
    throw CocoaError(.fileReadCorruptFile, userInfo: [NSFilePathErrorKey: file.path])
  }
  let w = im.width
  let h = im.height
  let ctx = CGContext(
    data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
    space: CGColorSpace(name: CGColorSpace.sRGB)!,
    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
  ctx.draw(im, in: CGRect(x: 0, y: 0, width: w, height: h))
  let t = tex(w, h, .rgba8Unorm, [.shaderRead], .shared)
  t.replace(
    region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: ctx.data!, bytesPerRow: w * 4)
  return t
}
// A coverage atlas. Each hanzi is optically centered, never deformed.
// Rotate the individual glyphs about the normal of the new baseline at every cut.
func atlas() -> MTLTexture {
  let w = 2048
  let ctx = CGContext(
    data: nil, width: w, height: w, bitsPerComponent: 8, bytesPerRow: w,
    space: CGColorSpaceCreateDeviceGray(), bitmapInfo: 0)!
  ctx.setFillColor(gray: 1, alpha: 1)
  func mask(
    _ ch: Character, _ x: CGFloat, _ y: CGFloat, _ height: CGFloat, _ maxW: CGFloat, _ font: String
  ) {
    let ft = CTFontCreateWithName(font as CFString, 460, nil)
    var u = String(ch).utf16.first!
    var g: CGGlyph = 0
    precondition(CTFontGetGlyphsForCharacters(ft, &u, &g, 1))
    guard let path = CTFontCreatePathForGlyph(ft, g, nil) else { return }
    let r = path.boundingBoxOfPath
    let scale = min(height / r.height, maxW / r.width)
    ctx.saveGState()
    ctx.translateBy(x: x, y: CGFloat(w) - y)
    ctx.scaleBy(x: scale, y: scale)
    ctx.translateBy(x: -r.midX, y: -r.midY)
    ctx.addPath(path)
    ctx.fillPath()
    ctx.restoreGState()
  }
  for (i, t) in ["火山", "留下", "一湾海", "涠洲岛"].enumerated() {
    for (j, ch) in t.enumerated() {
      mask(
        ch, CGFloat(256 + j * 512), CGFloat(256 + i * 512), ch == "一" ? 54 : 415, 417,
        "STSongti-SC-Bold")
    }
  }
  let msg = "WEIZHOU ISLAND"
  for (i, ch) in msg.enumerated() where ch != " " {
    mask(ch, 1792, CGFloat(82 + i * 144), 94, 135, "Baskerville-SemiBold")
  }
  let t = tex(w, w, .r8Unorm, [.shaderRead], .shared)
  t.replace(
    region: MTLRegionMake2D(0, 0, w, w), mipmapLevel: 0, withBytes: ctx.data!, bytesPerRow: w)
  return t
}
let type = atlas()
let logotype = try load("plates/title.png")
let parish = try load("plates/11_chapel.png")
let args = CommandLine.arguments
let mode = args[1]
let w = Int(args[2])!
let h = w * 9 / 16
let clean = args.contains("--clean")
let guide = args.contains("--guide")
let song = args.contains("--song")
let layer = tex(w, h, .rgba16Float, [.shaderRead, .shaderWrite, .renderTarget], .private)
let display = tex(w, h, .bgra8Unorm, [.shaderRead, .shaderWrite], .shared)
let size = MTLSize(width: w, height: h, depth: 1)
let group = MTLSize(width: 16, height: 8, depth: 1)
let pass = MTLRenderPassDescriptor()
pass.colorAttachments[0].texture = layer
pass.colorAttachments[0].loadAction = .load
pass.colorAttachments[0].storeAction = .store
let stride = w * h * 4
var pixels = Data(count: stride)
struct Shot: Decodable {
  var src: String
  var id, start, end: Int
  var x, y, bend, zin, zout, ink: Float
}
let edit = try JSONDecoder().decode(
  [Shot].self, from: Data(contentsOf: base.appendingPathComponent("edit.json")))
let walk = try JSONDecoder().decode(
  [[Float]].self, from: Data(contentsOf: base.appendingPathComponent("walk/positions.json")))
var selected = [Int]()
if mode == "sheet" {
  selected = edit.map { ($0.start + $0.end) / 2 }
} else if mode == "movie" {
  selected = Array(Int(args[3])!..<Int(args[4])!)
} else {
  selected = args.dropFirst(3).compactMap { Int($0) }
}
let effects = Stage()
var lastKey = ""
var current: MTLTexture = type
func draw(_ k: Int) throws {
  let sh = edit.last(where: { $0.start <= k })!
  let n = sh.id
  let step = k - sh.start
  let v = Float(step) / Float(sh.end - sh.start - 1)
  let t = Float(step) / 24
  var z = mix(sh.zin, sh.zout, t: v)
  let key = n == 26 ? String(format: "dial/%03d.png", step + 1) : "plates/\(sh.src).png"
  if n != 18 && lastKey != key {
    current = try load(key)
    lastKey = key
  }
  if n == 36 { z = mix(sh.zin, sh.zout, t: 1 - powf(1 - v, 1.6)) }
  let axes = SIMD4<Float>(sh.x, sh.y, sh.bend, z)
  let frame = SIMD4<Float>(Float(n), t, v, Float(k))
  let params = SIMD4<Float>(sh.ink, clean ? 0 : (song ? 2 : 1), guide ? 1 : 0, Float(w) / 1920)
  let walking = (sh.src == "36_stillwater")
  var pos = SIMD4<Float>(repeating: 0)
  if walking {
    let coord = walk[step]
    pos = SIMD4<Float>(
      coord[0], coord[1], coord[2], 0.5 * (walk[min(step + 1, 95)][0] - walk[max(step - 1, 0)][0]))
  }
  let block = [axes, frame, params, pos]
  let cmd = queue.makeCommandBuffer()!
  func run(_ pipe: MTLComputePipelineState, _ textures: [MTLTexture]) {
    let e = cmd.makeComputeCommandEncoder()!
    e.setComputePipelineState(pipe)
    for (i, t) in textures.enumerated() { e.setTexture(t, index: i) }
    block.withUnsafeBytes { e.setBytes($0.baseAddress!, length: $0.count, index: 0) }
    e.dispatchThreads(size, threadsPerThreadgroup: group)
    e.endEncoding()
  }
  var insert = parish
  if n == 4 { insert = try alphaPlate("shoal", step) }
  if walking { insert = try alphaPlate("walk", step) }
  run(scene, [current, layer, insert])
  effects.generate(n, t, v, axes)
  if !effects.mesh.isEmpty {
    let enc = cmd.makeRenderCommandEncoder(descriptor: pass)!
    enc.setRenderPipelineState(sprites)
    let buffer = effects.mesh.withUnsafeBytes { p in
      dev.makeBuffer(bytes: p.baseAddress!, length: p.count, options: .storageModeShared)!
    }
    enc.setVertexBuffer(buffer, offset: 0, index: 0)
    enc.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: effects.mesh.count)
    enc.endEncoding()
  }
  run(finish, [layer, display, type, logotype])
  cmd.commit()
  cmd.waitUntilCompleted()
  if let err = cmd.error { throw err }
  pixels.withUnsafeMutableBytes { ptr in
    display.getBytes(
      ptr.baseAddress!, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
  }
  try FileHandle.standardOutput.write(contentsOf: pixels)
}
for k in selected { try autoreleasepool { try draw(k) } }
