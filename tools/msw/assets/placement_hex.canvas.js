// 32 x 26 logical pixels, rendered at 128 x 104. Transparent outside the tile.
const sx = c.width / 32;
const sy = c.height / 26;
for (let y = 1; y < 25; y++) {
  const inset = Math.floor(Math.abs(y - 12) * 7 / 12);
  for (let x = 1 + inset; x < 31 - inset; x++) {
    const edge = y === 1 || y === 24 || x === 1 + inset || x === 30 - inset;
    ctx.fillStyle = edge ? '#315D91' : (y < 4 ? '#F6FCFF' : '#BEDCED');
    ctx.fillRect(x * sx, y * sy, sx, sy);
  }
}
