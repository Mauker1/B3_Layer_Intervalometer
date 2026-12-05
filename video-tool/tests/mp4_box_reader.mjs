// SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Reads an MP4 file back into its boxes, for the tests: enough of ISO/IEC 14496-12 to find a box by
// its path and read the fields the writer puts in it.

const CONTAINER_TYPES = new Set(['moov', 'trak', 'mdia', 'minf', 'dinf', 'stbl'])

export function joinedFile(parts) {
  const file = new Uint8Array(parts.reduce((total, part) => total + part.length, 0))
  parts.reduce((offset, part) => {
    file.set(part, offset)

    return offset + part.length
  }, 0)

  return file
}

/** The boxes directly inside `file` between `start` and `end`, containers opened. */
export function boxesIn(file, start = 0, end = file.length) {
  const view = new DataView(file.buffer, file.byteOffset, file.byteLength)
  const found = []
  const readFrom = (offset) => {
    if (offset >= end) return
    const declaredSize = view.getUint32(offset)
    const type = new TextDecoder().decode(file.subarray(offset + 4, offset + 8))
    const isLarge = declaredSize === 1
    const size = isLarge ? Number(view.getBigUint64(offset + 8)) : declaredSize
    const bodyStart = offset + (isLarge ? 16 : 8)
    const children = CONTAINER_TYPES.has(type) ? boxesIn(file, bodyStart, offset + size) : []
    found.push({ type, offset, size, bodyStart, body: file.subarray(bodyStart, offset + size), children })
    readFrom(offset + size)
  }
  readFrom(start)

  return found
}

/** The box at a path such as ['moov', 'trak', 'mdia', 'minf', 'stbl', 'stsz']. */
export function boxAt(boxes, path) {
  const [first, ...rest] = path
  const match = boxes.find((candidate) => candidate.type === first)
  if (!match) throw new Error(`no ${first} box`)

  return rest.length === 0 ? match : boxAt(match.children, rest)
}

/** The 32-bit words of a full box's body after its version and flags. */
export function fullBoxWords(fullBox) {
  const view = new DataView(fullBox.body.buffer, fullBox.body.byteOffset, fullBox.body.byteLength)
  const wordCount = (fullBox.body.length - 4) / 4

  return Array.from({ length: wordCount }, (_, wordNumber) => view.getUint32(4 + wordNumber * 4))
}

export const SAMPLE_TABLE = ['moov', 'trak', 'mdia', 'minf', 'stbl']
