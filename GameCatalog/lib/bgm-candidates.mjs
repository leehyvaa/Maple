// Audition-only candidates supplied by the user; these do not alter BGMTrackData.
import path from 'node:path';
import {catalogDir, readText, sound} from './common.mjs';

export function buildBgmCandidates(source = JSON.parse(readText(path.join(catalogDir, 'data/bgm-candidates.json')))) {
  const groups = source.groups || [];
  const groupIds = new Set(groups.map(group => group.id));
  const seen = new Set();
  const tracks = (source.tracks || []).filter(track => String(track.ruid || '').trim()).map(track => {
    const ruid = String(track.ruid).trim().toLowerCase();
    if (!track.id || seen.has(track.id) || !groupIds.has(track.group) || !/^[0-9a-f]{32}$/.test(ruid)
      || !track.title || !track.location || !track.fileName) {
      throw Error(`BGM 후보 데이터가 올바르지 않습니다: ${track.id || '(ID 없음)'}`);
    }
    seen.add(track.id);
    return {...track, ruid, audio: sound(ruid)};
  });
  return {sourceDate: source.sourceDate, groups, tracks, uniqueCount: new Set(tracks.map(track => track.ruid)).size};
}
