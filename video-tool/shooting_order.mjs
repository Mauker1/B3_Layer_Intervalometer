// SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Which of the chosen files are pictures, and in what order they were taken.
//
// A camera numbers its pictures as it takes them (DSC_0009.JPG, DSC_0010.JPG), so the order is the
// file names' order with the numbers read as numbers: DSC_0010 after DSC_0009, and IMG_10 after
// IMG_9 for a phone that does not pad. A file that is not a picture the browser can open is set
// aside and named, never dropped without a word.

const PICTURE_EXTENSIONS = new Set(['jpg', 'jpeg', 'png', 'webp'])

// Pictures a browser cannot open, named so the page can say what to do rather than just "skipped".
const UNREADABLE_PICTURE_ADVICE = new Map([
  ['heic', 'HEIC (an iPhone picture): set the camera to "Most Compatible" for JPEG, or convert them first.'],
  ['heif', 'HEIF: convert them to JPEG first.'],
  ['nef', 'a Nikon raw file: shoot JPEG, or export JPEGs from the raw files first.'],
  ['cr2', 'a Canon raw file: shoot JPEG, or export JPEGs from the raw files first.'],
  ['dng', 'a raw file: export JPEGs from the raw files first.'],
])

const shootingNumberOrder = new Intl.Collator('en', { numeric: true, sensitivity: 'base' })

/**
 * @template {{ name: string }} PictureFile
 * @param {PictureFile[]} chosenFiles
 * @returns {{ pictures: PictureFile[], setAside: { name: string, reason: string }[] }}
 */
export function picturesInShootingOrder(chosenFiles) {
  const pictures = chosenFiles
    .filter((file) => PICTURE_EXTENSIONS.has(extensionOf(file.name)))
    .sort((earlier, later) => shootingNumberOrder.compare(earlier.name, later.name))
  const setAside = chosenFiles
    .filter((file) => !PICTURE_EXTENSIONS.has(extensionOf(file.name)))
    .filter((file) => !isCameraBookkeeping(file.name))
    .map((file) => ({ name: file.name, reason: reasonSetAside(file.name) }))

  return { pictures, setAside }
}

function extensionOf(fileName) {
  const dot = fileName.lastIndexOf('.')

  return dot === -1 ? '' : fileName.slice(dot + 1).toLowerCase()
}

// Hidden files a Mac or a camera leaves in a folder: not pictures, and not worth a line each.
function isCameraBookkeeping(fileName) {
  return fileName.startsWith('.')
}

function reasonSetAside(fileName) {
  const advice = UNREADABLE_PICTURE_ADVICE.get(extensionOf(fileName))

  return advice ?? 'not a JPEG, PNG or WebP picture.'
}
