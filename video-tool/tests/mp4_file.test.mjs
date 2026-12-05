// SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
// SPDX-License-Identifier: AGPL-3.0-or-later
import { test } from 'node:test'
import assert from 'node:assert/strict'

import { durationRuns, mp4FileParts } from '../mp4_file.mjs'
import { SAMPLE_TABLE, boxAt, boxesIn, fullBoxWords, joinedFile } from './mp4_box_reader.mjs'

// Obviously not real H.264: the writer never looks inside a sample or the avcC record.
const PRETEND_AVC_CONFIGURATION = new Uint8Array([1, 0x64, 0, 0x28, 0xff, 0xe1, 0, 0])

function pretendSample(marker, isKeyframe, duration = 1000) {
  return { bytes: new Uint8Array(10 + marker).fill(marker), duration, isKeyframe }
}

function pretendMovie(samples) {
  return { width: 1920, height: 1280, timescale: 30000, avcConfiguration: PRETEND_AVC_CONFIGURATION, samples }
}

function writtenFile(samples) {
  const file = joinedFile(mp4FileParts(pretendMovie(samples)))

  return { file, boxes: boxesIn(file) }
}

test('the index comes before the samples, so playback can start early', () => {
  const { boxes } = writtenFile([pretendSample(1, true), pretendSample(2, false)])

  assert.deepEqual(boxes.map((found) => found.type), ['ftyp', 'moov', 'mdat'])
})

test('every sample sits where the chunk offset and the sizes say it does', () => {
  const samples = [pretendSample(1, true), pretendSample(2, false), pretendSample(3, false)]
  const { file, boxes } = writtenFile(samples)
  const [chunkOffset] = fullBoxWords(boxAt(boxes, [...SAMPLE_TABLE, 'stco'])).slice(1)
  const [, sampleCount, ...sizes] = fullBoxWords(boxAt(boxes, [...SAMPLE_TABLE, 'stsz']))

  assert.equal(sampleCount, 3)
  assert.deepEqual(sizes, samples.map((sample) => sample.bytes.length))
  sizes.reduce((offset, size, position) => {
    assert.deepEqual(file.subarray(offset, offset + size), samples[position].bytes)

    return offset + size
  }, chunkOffset)
})

test('the keyframes are listed by their sample number, counted from one', () => {
  const { boxes } = writtenFile([pretendSample(1, true), pretendSample(2, false), pretendSample(3, true)])
  const [keyframeCount, ...keyframeNumbers] = fullBoxWords(boxAt(boxes, [...SAMPLE_TABLE, 'stss']))

  assert.equal(keyframeCount, 2)
  assert.deepEqual(keyframeNumbers, [1, 3])
})

test('the movie and the track last as long as the samples together', () => {
  const { boxes } = writtenFile([pretendSample(1, true, 1000), pretendSample(2, false, 1000), pretendSample(3, false, 4000)])
  const [, , timescale, duration] = fullBoxWords(boxAt(boxes, ['moov', 'mvhd']))
  const [, , , mediaDuration] = fullBoxWords(boxAt(boxes, ['moov', 'trak', 'mdia', 'mdhd']))

  assert.equal(timescale, 30000)
  assert.equal(duration, 6000)
  assert.equal(mediaDuration, 6000)
})

test('the decoder configuration is carried as it came from the encoder', () => {
  const { boxes } = writtenFile([pretendSample(1, true)])
  const sampleEntry = boxAt(boxes, [...SAMPLE_TABLE, 'stsd'])
  const avcRecordAt = indexOfSequence(sampleEntry.body, new TextEncoder().encode('avcC'))

  assert.notEqual(avcRecordAt, -1)
  assert.deepEqual(
    sampleEntry.body.subarray(avcRecordAt + 4, avcRecordAt + 4 + PRETEND_AVC_CONFIGURATION.length),
    PRETEND_AVC_CONFIGURATION)
})

test('equal frame durations are written as one run, a held end frame as another', () => {
  const samples = [1, 2, 3].map((marker) => pretendSample(marker, marker === 1, 1000))

  assert.deepEqual(durationRuns([...samples, pretendSample(4, false, 90000)]), [
    { sampleCount: 3, duration: 1000 },
    { sampleCount: 1, duration: 90000 },
  ])
})

test('a video with no pictures is refused, not written empty', () => {
  assert.throws(() => mp4FileParts(pretendMovie([])), /at least one picture/)
})

test('a file that does not start on a keyframe is refused', () => {
  assert.throws(() => mp4FileParts(pretendMovie([pretendSample(1, false)])), /first sample must be a keyframe/)
})

test('a missing decoder configuration is refused', () => {
  const movie = { ...pretendMovie([pretendSample(1, true)]), avcConfiguration: undefined }

  assert.throws(() => mp4FileParts(movie), /no decoder configuration/)
})

function indexOfSequence(haystack, needle) {
  return haystack.findIndex((_, start) => needle.every((byte, offset) => haystack[start + offset] === byte))
}
