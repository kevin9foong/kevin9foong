// Draws assets/header-*.svg: one dot for each of my pull requests merged into FormSG, placed by month.
// Run `node scripts/header.mjs` with the GitHub CLI signed in, then update the count and dates in README.md.
import { execFileSync } from 'node:child_process'
import { writeFileSync } from 'node:fs'

const NAME = { d: 'M4.7 0V-45H12.8V-25.6L32.6 -45H42.9L26 -28.5L43.8 0H34.3L20.2 -22.9L12.8 -15.6V0ZM62.3 0.8Q57.4 0.8 53.6 -1.4Q49.9 -3.5 47.7 -7.5Q45.5 -11.5 45.5 -16.9Q45.5 -22.3 47.7 -26.3Q49.8 -30.2 53.6 -32.4Q57.3 -34.5 62.2 -34.5Q64.9 -34.5 67.7 -33.7Q70.5 -32.8 72.9 -30.7Q75.2 -28.6 76.6 -24.8Q78.1 -21 78.1 -15.2H50.5V-20.1H71.2L70 -18.4Q69.8 -22.2 68.7 -24.5Q67.6 -26.8 65.9 -27.8Q64.1 -28.8 62 -28.8Q59.3 -28.8 57.5 -27.4Q55.6 -25.9 54.7 -23.2Q53.7 -20.5 53.7 -16.8Q53.7 -11.3 55.9 -8.2Q58.1 -5.1 62.3 -5.1Q65.2 -5.1 67.2 -6.6Q69.2 -8.1 70.2 -11L77.4 -9Q76.2 -5.7 73.9 -3.5Q71.7 -1.4 68.7 -0.3Q65.7 0.8 62.3 0.8ZM92.6 0 79.9 -33.8H88.5L97.8 -5.2H96.9L106.1 -33.8H114.7L102 0ZM118.8 0V-33.8H126.6V0ZM122.7 -38.4Q120.3 -38.4 118.7 -39.9Q117.2 -41.5 117.2 -43.9Q117.2 -46.3 118.7 -47.8Q120.3 -49.3 122.7 -49.3Q125.1 -49.3 126.6 -47.8Q128.2 -46.3 128.2 -43.9Q128.2 -41.5 126.6 -39.9Q125.1 -38.4 122.7 -38.4ZM134 0V-33.8H141.5V-26L141.2 -27.4Q142.7 -30.6 145.5 -32.6Q148.4 -34.5 152.4 -34.5Q156.2 -34.5 158.8 -32.8Q161.3 -31.1 162.6 -28Q163.9 -25 163.9 -20.8V0H156.2V-20.3Q156.2 -24.1 154.8 -26.3Q153.4 -28.5 150.1 -28.5Q146.3 -28.5 144.1 -25.5Q141.8 -22.4 141.8 -16.3V0ZM183.3 0V-45H213.8V-38.2H191.4V-26.9H211.2V-20.1H191.4V0ZM232.9 0.8Q227.9 0.8 224.1 -1.4Q220.4 -3.7 218.2 -7.7Q216.1 -11.7 216.1 -16.9Q216.1 -22.1 218.2 -26.1Q220.4 -30.1 224.1 -32.3Q227.9 -34.5 232.9 -34.5Q237.9 -34.5 241.7 -32.3Q245.4 -30.1 247.6 -26.1Q249.7 -22.1 249.7 -16.9Q249.7 -11.6 247.6 -7.7Q245.4 -3.7 241.7 -1.4Q237.9 0.8 232.9 0.8ZM232.9 -5.1Q236.9 -5.1 239.2 -8.3Q241.5 -11.4 241.5 -16.9Q241.5 -22.3 239.2 -25.5Q236.9 -28.6 232.9 -28.6Q228.9 -28.6 226.6 -25.5Q224.3 -22.3 224.3 -16.9Q224.3 -11.4 226.6 -8.3Q228.9 -5.1 232.9 -5.1ZM269.7 0.8Q264.8 0.8 261 -1.4Q257.2 -3.7 255.1 -7.7Q252.9 -11.7 252.9 -16.9Q252.9 -22.1 255.1 -26.1Q257.2 -30.1 261 -32.3Q264.8 -34.5 269.7 -34.5Q274.7 -34.5 278.5 -32.3Q282.3 -30.1 284.4 -26.1Q286.5 -22.1 286.5 -16.9Q286.5 -11.6 284.4 -7.7Q282.3 -3.7 278.5 -1.4Q274.7 0.8 269.7 0.8ZM269.7 -5.1Q273.7 -5.1 276 -8.3Q278.3 -11.4 278.3 -16.9Q278.3 -22.3 276 -25.5Q273.7 -28.6 269.7 -28.6Q265.7 -28.6 263.4 -25.5Q261.1 -22.3 261.1 -16.9Q261.1 -11.4 263.4 -8.3Q265.7 -5.1 269.7 -5.1ZM291.9 0V-33.8H299.3V-26L299.1 -27.4Q300.5 -30.6 303.4 -32.6Q306.2 -34.5 310.3 -34.5Q314.1 -34.5 316.6 -32.8Q319.2 -31.1 320.5 -28Q321.7 -25 321.7 -20.8V0H314V-20.3Q314 -24.1 312.6 -26.3Q311.2 -28.5 307.9 -28.5Q304.2 -28.5 301.9 -25.5Q299.6 -22.4 299.6 -16.3V0ZM341.3 13Q333.3 13 329.5 10.8Q325.7 8.7 325.7 4.2Q325.7 1.6 327.1 -0.3Q328.5 -2.1 331.2 -3Q330 -3.8 329.3 -5Q328.6 -6.2 328.6 -7.6Q328.6 -9.5 329.8 -10.9Q330.9 -12.3 333.1 -12.9Q330.6 -14.5 329.2 -16.9Q327.8 -19.4 327.8 -22.6Q327.8 -26.3 329.5 -28.9Q331.3 -31.6 334.4 -33.1Q337.5 -34.5 341.8 -34.5Q346.1 -34.5 349.2 -33.1Q352.4 -31.6 354.1 -28.9Q355.9 -26.2 355.9 -22.6Q355.9 -19 354.1 -16.4Q352.4 -13.7 349.2 -12.3Q346 -10.8 341.7 -10.8H339.2Q335.8 -10.8 335.8 -8.9Q335.8 -7 339.2 -7H346Q349.7 -7 352.1 -6.2Q354.5 -5.3 355.9 -3.9Q357.4 -2.4 358 -0.6Q358.6 1.2 358.6 3Q358.6 8.1 354.7 10.5Q350.8 13 342.7 13ZM341.4 7.7H342.8Q350.7 7.7 350.7 3Q350.7 1.1 349.3 -0.1Q347.9 -1.4 344.4 -1.4H339.4Q337 -1.4 335.2 -0.3Q333.5 0.8 333.5 3.2Q333.5 5.5 335.4 6.6Q337.3 7.7 341.4 7.7ZM341.8 -15.8Q345 -15.8 346.7 -17.6Q348.5 -19.3 348.5 -22.6Q348.5 -25.9 346.7 -27.7Q345 -29.5 341.8 -29.5Q338.6 -29.5 336.9 -27.7Q335.2 -25.9 335.2 -22.6Q335.2 -19.3 336.9 -17.6Q338.6 -15.8 341.8 -15.8ZM347 -30.2V-33.6Q347 -36.5 348.8 -38.1Q350.6 -39.7 353.7 -39.7H357.3V-33.9H353.7Q352.7 -33.9 352.4 -33.5Q352.1 -33.2 352.1 -32.1V-30.2Z', capHeight: 45.0 }

const LAYOUTS = {
  wide: { width: 846, nameScale: 1, dotsPerRow: 3, pitch: 8, monthGap: 3.3, radius: 2.7, gap: 44, yearSize: 13 },
  narrow: { width: 360, nameScale: 0.72, dotsPerRow: 2, pitch: 5, monthGap: 1.65, radius: 1.75, gap: 30, yearSize: 12 },
}

const THEMES = {
  light: { ink: '#1f2328', year: '#59636e', from: [122, 143, 184], to: [66, 84, 214] },
  dark: { ink: '#f0f6fc', year: '#9198a1', from: [74, 88, 122], to: [148, 163, 255] },
}

function fetchMergeDates() {
  const query = 'author:kevin9foong is:pr is:merged is:public repo:opengovsg/FormSG'
  const output = execFileSync('gh', [
    'api', '-X', 'GET', 'search/issues', '--paginate',
    '-f', `q=${query}`, '-f', 'per_page=100', '--jq', '.items[].pull_request.merged_at',
  ], { encoding: 'utf8' })
  return output.trim().split('\n').sort()
}

const monthIndex = (date) => Number(date.slice(0, 4)) * 12 + Number(date.slice(5, 7)) - 1

function draw(dates, layout, theme) {
  const { width, nameScale, dotsPerRow, pitch, monthGap, radius, gap, yearSize } = layout
  const first = monthIndex(dates[0])
  const stacked = new Map()
  const placed = dates.map((date) => {
    const month = monthIndex(date) - first
    const position = stacked.get(month) ?? 0
    stacked.set(month, position + 1)
    return { month, column: position % dotsPerRow, row: Math.floor(position / dotsPerRow) }
  })

  const monthWidth = dotsPerRow * pitch + monthGap
  const nameHeight = NAME.capHeight * nameScale
  const rows = Math.max(...placed.map((dot) => dot.row)) + 1
  const floor = 4 + nameHeight + gap + rows * pitch
  const height = Math.ceil(floor + yearSize * 2)
  const lastMonth = placed.at(-1).month

  const dots = placed.map(({ month, column, row }, i) => {
    const age = month / lastMonth
    const fill = theme.from.map((start, c) => Math.round(start + (theme.to[c] - start) * age))
    const cx = (month * monthWidth + column * pitch + radius).toFixed(1)
    const cy = (floor - row * pitch - radius).toFixed(1)
    const delay = ((i / placed.length) * 1.6).toFixed(2)
    return `<circle cx="${cx}" cy="${cy}" r="${radius}" fill="rgb(${fill})" style="animation-delay:${delay}s"/>`
  })

  const years = []
  for (let month = 0; month <= lastMonth; month++) {
    const isJanuary = (first + month) % 12 === 0
    if (month > 0 && !isJanuary) continue
    const x = (month * monthWidth).toFixed(1)
    years.push(`<text x="${x}" y="${(floor + yearSize * 1.6).toFixed(1)}">${Math.floor((first + month) / 12)}</text>`)
  }

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}">
<style>
text{font:${yearSize}px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:${theme.year}}
circle{animation:settle .7s cubic-bezier(.16,1,.3,1) backwards}
@keyframes settle{from{opacity:0;transform:translateY(-14px)}}
@media (prefers-reduced-motion:reduce){circle{animation:none}}
</style>
<path transform="translate(0 ${(4 + nameHeight).toFixed(1)}) scale(${nameScale})" fill="${theme.ink}" d="${NAME.d}"/>
${dots.join('\n')}
${years.join('\n')}
</svg>
`
}

const dates = fetchMergeDates()
for (const [layoutName, layout] of Object.entries(LAYOUTS)) {
  for (const [themeName, theme] of Object.entries(THEMES)) {
    writeFileSync(new URL(`../assets/header-${layoutName}-${themeName}.svg`, import.meta.url), draw(dates, layout, theme))
  }
}
console.log(`${dates.length} merged pull requests, ${dates[0].slice(0, 7)} to ${dates.at(-1).slice(0, 7)}`)
