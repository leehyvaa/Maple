"use strict";

// Native polygon arrows stay legible with any UI font. Runtime owns color and direction.
function authorDirection(b, parent, x, y) {
  b.polygon(parent + '/Direction', {
    anchor: 'top-left', pivot: [.5, .5], pos: [x, -y], rect_size: [12, 16],
    points: [[-2,-8],[2,-8],[2,1],[6,1],[0,8],[-6,1],[-2,1]],
    color: '#D1292E', enable: false,
  });
}

function applyInspectionDirections(b) {
  for (const e of b.listEntities()) {
    if (/\/Inspection\/(Boss|Selected)\/StatRow\d+$/.test(e.path)) {
      authorDirection(b, e.path, 15, 36);
      b.patch(e.path + '/Value', {pos: [30,-25], rect_size: [182,22]});
    } else if (/\/Inspection\/(Boss|Selected)\/Slot\d+$/.test(e.path)
        || /\/Inspection\/PartySkills\/Member\d+\/Effects\/Slot\d+$/.test(e.path)
        || /\/(Party|Monster)HPTemplate\/InspectionStrip\/Slot\d+$/.test(e.path)) {
      authorDirection(b, e.path, e.size[0] - 7, 10);
    }
  }
  return b;
}

module.exports = {applyInspectionDirections};
