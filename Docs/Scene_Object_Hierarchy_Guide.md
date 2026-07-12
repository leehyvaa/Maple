# Scene Object Hierarchy Guide

## Purpose

This document defines the ownership and hierarchy rules for scene objects in DungeonExplorers. The goal is to keep imported MapleStory map data stable while making user-authored gameplay objects easy to find, replace, and remove.

## Current audit result

- `map/map01.map` is a MapleTile map (`TileMapMode = 0`).
- The map contains imported MapleStory environment nodes such as footholds, ropes, tile maps, map layers, map objects, NPCs, and portals.
- These imported nodes are engine/importer-managed topology. Their flat placement under `/maps/map01` is not treated as an application-domain folder structure.
- No DungeonExplorers gameplay state or player-specific Run state is stored on the map root.
- Player-specific ownership, persistence, and request bridge components are attached to each Player Entity at runtime.
- UI documents follow the common `UIGroup -> ScreenRoot -> Window/Dim -> Content` hierarchy.

## Ownership zones

### 1. Imported Environment Zone

The existing foothold, rope, tile map, map layer, map object, NPC, and portal nodes in `map01` belong to the imported environment zone.

- Do not rename or reparent these nodes merely for visual folder organization.
- Do not attach player-specific state, persistence state, or active Run state to them.
- Re-import or replace the source map when large environment changes are required.

### 2. Player Runtime Zone

Player-specific systems belong to the Player Entity.

- Ownership and authorization use `PlayerComponent.UserId` and `ProfileCode`.
- Saved domain components and request bridge components are attached to the owning Player Entity.
- Active Run state is keyed by the player/profile/run and must never be shared through the static map root.

### 3. User-authored Map Content Zone

New map-scoped content should use a small number of explicit roots when actual objects exist. Do not create empty organizational entities.

Recommended roots:

- `Gameplay`: map-scoped controllers and encounter orchestration.
- `SpawnAnchors`: player, monster, projectile, and effect spawn markers.
- `Presentation`: map-scoped cameras, effects, and non-UI presentation helpers.
- `Debug`: development-only helpers that can be removed as one unit.

Repeated entities should be authored as `.model` templates and spawned or placed as model instances. Avoid copying large inline component sets into the map.

## UI hierarchy and naming

- One UI document owns one feature or navigation surface.
- Use `ScreenRoot` below the UIGroup root.
- Use explicit state containers such as `HomeScreen`, `SquadScreen`, `NodeScreen`, and `ResultScreen`.
- Only the active screen and its required overlays should be visible.
- Overlay children use role names such as `LoadingMessage` and `SubmittingMessage`, not generic names such as `Text`.
- Runtime scripts should bind UI entities by UUID generated through UIBuilder. Do not depend on fragile string paths when a binding is available.

## Change checklist

Before adding or moving a scene object:

1. Decide whether its lifetime is world-wide, map-scoped, or entity-scoped.
2. Keep world-wide managers in `@Logic`, map-scoped behavior on a map entity, and actor behavior on that actor.
3. Keep player-specific state on the Player Entity.
4. Preserve imported environment topology unless the source map itself is being replaced.
5. Use MapBuilder, ModelBuilder, or UIBuilder for structured files.
6. Refresh the Maker workspace and verify build and runtime logs after the change.
