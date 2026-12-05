// SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
// SPDX-License-Identifier: AGPL-3.0-or-later
import { test } from 'node:test'
import assert from 'node:assert/strict'

import {
  PUBLISHED_TOOL_ADDRESS, cannotEncodeSentence, picturesSentence, planSentence, resultSentence, setAsideLines, shapeNote,
} from '../plan_wording.mjs'
import { videoPlan } from '../video_plan.mjs'

const TREE_PLAN = videoPlan({
  pictureCount: 449, pictureWidth: 4608, pictureHeight: 3072, size: '1080p', framesPerSecond: 30, endHoldSeconds: 3,
})

test('the pictures are counted and named from first to last', () => {
  const pictures = [{ name: 'DSC_0001.JPG' }, { name: 'DSC_0002.JPG' }, { name: 'DSC_0449.JPG' }]

  assert.equal(picturesSentence(pictures, 4608, 3072), '3 pictures, DSC_0001.JPG to DSC_0449.JPG, 4608 x 3072.')
})

test('the plan says how long the pictures run, the hold, and the whole', () => {
  assert.equal(planSentence(TREE_PLAN, 449),
    '449 pictures at 30 a second: 15.0 s, then the last picture for 3.0 s: 18.0 s in all, 1920 x 1280.')
})

test('with no hold the plan is one length', () => {
  const plan = { ...TREE_PLAN, holdFrames: 0, seconds: TREE_PLAN.picturesSeconds }

  assert.equal(planSentence(plan, 449), '449 pictures at 30 a second: 15.0 s, 1920 x 1280.')
})

test('hundreds of raw files beside the JPEGs make one line, not hundreds', () => {
  const rawFiles = Array.from({ length: 449 }, (_, taken) => ({ name: `DSC_${taken}.NEF`, reason: 'a Nikon raw file.' }))
  const lines = setAsideLines([...rawFiles, { name: 'notes.txt', reason: 'not a picture.' }])

  assert.deepEqual(lines, [
    'Set aside: 449 files (DSC_0.NEF and others), a Nikon raw file.',
    'Set aside: notes.txt, not a picture.',
  ])
})

test('the result gives the length, the size and the file size', () => {
  assert.equal(resultSentence(TREE_PLAN, 23_456_789, 54.4),
    '18.0 s, 1920 x 1280, 30 frames a second, 23.5 MB. Made in 54 s.')
})

test('pictures of another shape are said, and nothing is said when there are none', () => {
  assert.equal(shapeNote([]), null)
  assert.match(shapeNote(['DSC_0200.JPG']), /^DSC_0200\.JPG had another shape .* it is shown whole/)
})

test('a page opened over plain http, from a printer, says to open the published tool', () => {
  const sentence = cannotEncodeSentence(false, false)

  assert.match(sentence, /plain http/)
  assert.ok(sentence.includes(PUBLISHED_TOOL_ADDRESS))
})

test('a secure page in a browser with no encoder names the browsers that have one', () => {
  assert.match(cannotEncodeSentence(true, false), /Chrome, Edge or Safari/)
})

test('a secure page with an encoder has nothing to say', () => {
  assert.equal(cannotEncodeSentence(true, true), null)
})
