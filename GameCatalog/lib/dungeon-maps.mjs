// Dungeon map tab data: each dungeon's node graph (DungeonGraphData/GraphNodeData/NodeData/EdgeData) over the
// same terrain the manual exploration map draws (PresentationAssetData DUNGEON.<id>.MAP_REPEAT_BACKDROP, else
// MAP_BACKDROP, else the theme's lower-grade art like PresentationAssetCatalogLogic.FindRuid). Mirrors
// DungeonCatalogLoaderLogic: a graph owns its listed nodes and every edge whose two ends are both in it. Node roles
// other than start/boss/hidden-boss anchor are reshuffled per run (DungeonExplorationRulesSupportLogic.
// BuildSessionNodeLayout), so the authored role is shown as a seat only. Merged dungeons (2026-10-24) sit on the
// 73-node MERGED_RING graph: every seat keeps its depth band (INNER/GATE/OUTER) and PlaceMergedRingRoles puts the two
// mid-bosses on opposite GATE seats and one chest in each half. Retired source dungeons (dispatchable=false) stay in
// the catalog for stored runs but are no longer dispatched.
import {tryLoad, image, labels} from './common.mjs';
import {linkOf} from './catalog.mjs';

// ManualExplorationUI GraphClip/TerrainLayer: nine tiles of max(viewport w, h) = 1384 units, one centered on (0, 0).
const TERRAIN_TILE = 1384;
const VIEWPORT = {w: 1384, h: 744};
// Roles BuildSessionNodeLayout moves between seats every run (N59 stays put: the guided ore seat).
const MOVABLE = new Set(['MONSTER', 'ELITE', 'FARMING', 'EVENT', 'PORT', 'TREASURE']);
// The merged ring also moves its mid-bosses (within GATE) and its chests (one per half) by PlaceMergedRingRoles.
const MERGED_MOVABLE = new Set([...MOVABLE, 'MID_BOSS']);
const ROLE = {START: '출발', BOSS: '보스', MID_BOSS: '중간보스', MONSTER: '몬스터', ELITE: '정예', FARMING: '채집',
  EVENT: '이벤트', PORT: '휴식처', REST: '휴식', TREASURE: '보물', ALTAR: '제단'};
const BAND = {INNER: '안쪽', GATE: '경계', OUTER: '바깥'};
// PresentationAssetCatalogLogic.FindRuid theme suffix aliases for the lower-grade fallback art.
const THEME_ART_ALIAS = {CANYON: 'UNDERWATER', VOLCANO: 'LAVA', GLACIER: 'SNOW'};

function fallbackKey(dungeonId, slot) {
  const match = /^DUN_[A-Z]+_(.+)$/.exec(String(dungeonId).toUpperCase());
  if (!match) return '';
  const suffix = THEME_ART_ALIAS[match[1]] || match[1];
  return `DUNGEON.DUN_LOW_${suffix}.${slot}`;
}

export function buildDungeonMaps(warn) {
  const nodes = new Map(tryLoad('DungeonNodeData.csv', warn).map(r => [r.nodeId, r]));
  const edges = tryLoad('DungeonEdgeData.csv', warn);
  const assets = new Map(tryLoad('PresentationAssetData.csv', warn).map(r => [r.assetKey, r]));
  const graphRows = tryLoad('DungeonGraphData.csv', warn).filter(r => r.enabled === 'true');
  const memberRows = tryLoad('DungeonGraphNodeData.csv', warn).filter(r => r.enabled === 'true');
  const graphs = {};
  for (const g of graphRows) {
    const merged = g.layoutKind === 'MERGED_RING';
    const movable = merged ? MERGED_MOVABLE : MOVABLE;
    const members = memberRows.filter(m => m.graphId === g.graphId);
    const ids = new Set(members.map(m => m.nodeId));
    const list = [];
    for (const m of members) {
      const n = nodes.get(m.nodeId);
      if (!n) { warn(`던전 지도 ${g.graphId}: 노드 정의 없음 ${m.nodeId}`); continue; }
      const type = n.nodeType;
      const fixed = !movable.has(type) || n.hiddenBossAnchor === 'true' || n.nodeId === 'N59';
      list.push({id: n.nodeId, x: Number(n.x), y: Number(n.y), type, typeLabel: ROLE[type] || type, fixed,
        start: m.isStart === 'true', startOrder: Number(m.startOrder) || 0, boss: n.nodeId === g.bossNodeId,
        hiddenAnchor: n.hiddenBossAnchor === 'true', order: Number(n.presentationOrder) || 0,
        band: n.depthBand || ''});
    }
    list.sort((a, b) => a.order - b.order);
    const links = edges.filter(e => ids.has(e.fromNodeId) && ids.has(e.toNodeId))
      .map(e => ({id: e.edgeId, from: e.fromNodeId, to: e.toNodeId, cost: Number(e.cost) || 1, closeable: e.closeable === 'true'}));
    const roleCounts = {};
    const bandCounts = {};
    for (const n of list) {
      roleCounts[n.type] = (roleCounts[n.type] || 0) + 1;
      if (n.band) bandCounts[n.band] = (bandCounts[n.band] || 0) + 1;
    }
    graphs[g.graphId] = {id: g.graphId, sizeClass: g.sizeClass, partyCount: Number(g.partyCount), bossNodeId: g.bossNodeId,
      layoutKind: g.layoutKind || '', merged, nodes: list, edges: links, roleCounts, bandCounts};
  }
  const catalog = tryLoad('DungeonCatalogData.csv', warn);
  const nameOf = new Map(catalog.map(r => [r.dungeonId, r.displayName]));
  const maps = catalog.map(r => {
    const graph = graphs[r.nodeMapId];
    if (!graph) warn(`던전 지도 ${r.dungeonId}: 그래프 ${r.nodeMapId}가 없거나 비활성입니다`);
    const exactRepeat = assets.get(`DUNGEON.${r.dungeonId}.MAP_REPEAT_BACKDROP`);
    const exactStill = assets.get(`DUNGEON.${r.dungeonId}.MAP_BACKDROP`);
    // FindRuid: an exact row wins, otherwise the theme's lower-grade art for the same slot.
    const repeatKey = exactRepeat?.ruid ? `DUNGEON.${r.dungeonId}.MAP_REPEAT_BACKDROP` : fallbackKey(r.dungeonId, 'MAP_REPEAT_BACKDROP');
    const stillKey = exactStill?.ruid ? `DUNGEON.${r.dungeonId}.MAP_BACKDROP` : fallbackKey(r.dungeonId, 'MAP_BACKDROP');
    const repeat = assets.get(repeatKey);
    const still = assets.get(stillKey);
    const row = repeat?.ruid ? repeat : still;
    const key = repeat?.ruid ? repeatKey : stillKey;
    const outer = r.outerSourceDungeonId || '';
    const inner = r.innerSourceDungeonId || '';
    return {id: r.dungeonId, name: r.displayName, grade: r.grade, gradeOrder: Number(r.gradeOrder),
      gradeLabel: labels.dungeonGrade[r.grade] || labels.gradeByOrder[r.gradeOrder] || r.grade, theme: r.themeId,
      themeLabel: labels.theme[r.themeId] || r.themeId, enabled: r.enabled === 'true', graphId: r.nodeMapId,
      dispatchable: r.dispatchable !== 'false', merged: outer !== '' && inner !== '',
      outerSource: outer, outerSourceName: nameOf.get(outer) || outer,
      innerSource: inner, innerSourceName: nameOf.get(inner) || inner,
      backdrop: image(row?.ruid), repeat: !!repeat?.ruid, backdropKey: row?.ruid ? key : '',
      link: linkOf(row?.ruid, `PresentationAssetData ${key || `DUNGEON.${r.dungeonId}.MAP_BACKDROP`}`, warn, `던전 지도 ${r.dungeonId}`)};
  });
  return {maps, graphs, tileSize: TERRAIN_TILE, viewport: VIEWPORT, roleLabels: ROLE, bandLabels: BAND};
}
