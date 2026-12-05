// SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
// SPDX-License-Identifier: AGPL-3.0-or-later
import { test } from 'node:test'
import assert from 'node:assert/strict'

import { h264Codec, videoPlan, videoSize } from '../video_plan.mjs'

// The Nikon D3100's largest JPEG, 4608 x 3072 (3:2), and the showcase tree's 449 layers.
const D3100_PICTURE = { pictureWidth: 4608, pictureHeight: 3072 }
const TREE_PRINT = { ...D3100_PICTURE, pictureCount: 449, framesPerSecond: 30, endHoldSeconds: 3 }

test('a 3:2 camera picture at 1080p keeps its shape, as the guide\'s ffmpeg line does', () => {
  assert.deepEqual(videoSize(4608, 3072, 1920), { width: 1920, height: 1280 })
})

test('a picture narrower than the chosen size is not enlarged', () => {
  assert.deepEqual(videoSize(1280, 720, 1920), { width: 1280, height: 720 })
})

test('both sides come out even, as 4:2:0 colour needs', () => {
  const { width, height } = videoSize(4000, 2999, 1919)

  assert.equal(width % 2, 0)
  assert.equal(height % 2, 0)
})

test('the tree print: 449 pictures at 30 a second plus 3 seconds on the last one', () => {
  const plan = videoPlan({ ...TREE_PRINT, size: '1080p' })

  assert.equal(plan.holdFrames, 90)
  assert.equal(plan.frameCount, 539)
  assert.equal(plan.seconds.toFixed(2), '17.97')
  assert.equal(plan.picturesSeconds.toFixed(2), '14.97')
})

test('no end hold adds no frames', () => {
  assert.equal(videoPlan({ ...TREE_PRINT, size: '1080p', endHoldSeconds: 0 }).frameCount, 449)
})

test('frame timing: whole ticks per frame and a keyframe every second', () => {
  const plan = videoPlan({ ...TREE_PRINT, size: '1080p', framesPerSecond: 24 })

  assert.equal(plan.timescale / plan.ticksPerFrame, 24)
  assert.equal(plan.keyframeEvery, 24)
})

test('1080p of a 3:2 camera at 30 a second asks for High at level 5.0', () => {
  // 1920 x 1280 is 120 x 80 = 9600 macroblocks, over level 4.2's 8704.
  assert.equal(videoPlan({ ...TREE_PRINT, size: '1080p' }).codec, 'avc1.640032')
})

test('16:9 1080p at 30 a second fits level 4.0', () => {
  assert.equal(h264Codec(1920, 1080, 30, 9_400_000), 'avc1.640028')
})

test('4K of a 3:2 camera is narrowed to the largest level 5.1 holds, not refused', () => {
  // 3840 x 2560 is 240 x 160 = 38400 macroblocks, over 5.1's and 5.2's 36864, and Chrome's encoder
  // refuses level 6.0. 3744 x 2496 is 234 x 156 = 36504, and at 30 a second just over 5.1's
  // macroblocks a second, so 5.2.
  const plan = videoPlan({ ...TREE_PRINT, size: '4K' })

  assert.deepEqual([plan.width, plan.height], [3744, 2496])
  assert.equal(plan.codec, 'avc1.640034')
})

test('4K of a 16:9 picture is the full 3840 x 2160', () => {
  assert.deepEqual(videoSize(5472, 3078, 3840), { width: 3840, height: 2160 })
})

test('4K of a 16:9 picture fits level 5.1', () => {
  assert.equal(h264Codec(3840, 2160, 30, 40_000_000), 'avc1.640033')
})

test('a size no H.264 level holds gets no codec rather than a wrong one', () => {
  assert.equal(h264Codec(16384, 16384, 30, 1_000_000), null)
})
