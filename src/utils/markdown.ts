import DOMPurify from 'dompurify'
import { marked } from 'marked'

marked.setOptions({
  gfm: true,
  breaks: true
})

const legacyBorder = /^\s*\+[\-+=:| ]+\+\s*$/
const legacyPipe = /^\s*\|.*\|\s*$/

function isMarkdownSeparator(line: string) {
  if (!legacyPipe.test(line)) return false
  const cells = line.trim().slice(1, -1).split('|').map((cell) => cell.trim())
  return cells.length > 0 && cells.every((cell) => /^:?-{3,}:?$/.test(cell))
}

function legacyRow(line: string) {
  const value = line.trim().slice(1, -1)
  return value.split('|').map((cell) => cell.trim())
}

function markdownRow(row: string[], width: number) {
  return `|${Array.from({ length: width }, (_, index) => ` ${row[index] ?? ''} `.replaceAll('|', '\\|')).join('|')}|`
}

/** Convert the ASCII tables present in the original LeetCode import to GFM. */
export function normalizeLegacyTables(raw: string) {
  const lines = raw.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n')
  const output: string[] = []
  let index = 0
  while (index < lines.length) {
    if (!legacyBorder.test(lines[index]) || !legacyPipe.test(lines[index + 1] ?? '')) {
      output.push(lines[index++])
      continue
    }
    const rows: string[][] = []
    const start = index
    let hasClosingBorder = false
    while (index < lines.length && (legacyBorder.test(lines[index]) || legacyPipe.test(lines[index]))) {
      if (legacyPipe.test(lines[index])) rows.push(legacyRow(lines[index]))
      if (index > start && legacyBorder.test(lines[index])) hasClosingBorder = true
      index++
    }
    if (!hasClosingBorder || rows.length === 0) {
      output.push(lines[start])
      index = start + 1
      continue
    }
    const width = Math.max(...rows.map((row) => row.length))
    output.push(markdownRow(rows[0], width))
    output.push(`|${Array.from({ length: width }, () => ' --- ').join('|')}|`)
    rows.slice(1).forEach((row) => output.push(markdownRow(row, width)))
  }
  return normalizeMarkdownTableBoundaries(output.join('\n'))
}

/**
 * Marked follows the GFM table grammar and may treat immediately-following
 * prose as another table row when the source omits a blank line.  Imported
 * LeetCode descriptions commonly have exactly that shape (the primary-key
 * explanation follows the last schema row).  Insert explicit boundaries while
 * preserving fenced code blocks and normal pipe-table content.
 */
function normalizeMarkdownTableBoundaries(raw: string) {
  const lines = raw.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n')
  const output: string[] = []
  let fenced = false
  let index = 0
  while (index < lines.length) {
    const line = lines[index]
    if (/^\s*```/.test(line)) {
      fenced = !fenced
      output.push(line)
      index += 1
      continue
    }
    const startsTable = !fenced && legacyPipe.test(line) && isMarkdownSeparator(lines[index + 1] ?? '')
    if (!startsTable) {
      output.push(line)
      index += 1
      continue
    }

    if (output.length && output[output.length - 1].trim() !== '') output.push('')
    while (index < lines.length && legacyPipe.test(lines[index])) {
      output.push(lines[index])
      index += 1
    }
    if (index < lines.length && lines[index].trim() !== '') output.push('')
  }
  return output.join('\n')
}

/** Render untrusted problem Markdown into a safe HTML fragment for v-html. */
export function renderMarkdown(raw: string | null | undefined) {
  if (!raw) return ''
  const markdown = normalizeLegacyTables(raw)
  const html = marked.parse(markdown, { async: false }) as string
  return DOMPurify.sanitize(html, {
    USE_PROFILES: { html: true },
    ADD_ATTR: ['target', 'rel']
  })
}
