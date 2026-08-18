# BehaviourTree Authoring Spec

- **Project root**: `C:\DungeonExplorers`
- **Engine CoreVersion**: `26.7.0.0`
- **Generated**: 2026-08-18 03:18:13
- **Discovered**: 0 action nodes, 0 decorator nodes, 0 custom composite nodes

> Compact catalog for tree construction. Custom-node UUIDs were read from real `.codeblock` files in this project -- never invent them.

---

## 1. Composite nodes

| nodeName | definitionId | btNodeType |
|---|---|---|
| `SequenceNode` | `SequenceNode` | 1 |
| `SelectorNode` | `SelectorNode` | 1 |
| `ParallelNode` | `ParallelNode` | 1 |

## 2. Custom action nodes

_(none discovered)_

## 3. Custom decorator nodes

_(none discovered)_

## 4. Type map

Use this for `nodeProperties[].propertyType.type` and `Blackboard.Variables[].Type.type`. `ObjectValue shape` applies to Blackboard variables.

| mlua type | serialized type | ObjectValue shape |
|---|---|---|
| `bool` | `System.Boolean, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089` | `true / false` |
| `boolean` | `System.Boolean, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089` | `true / false` |
| `string` | `System.String, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089` | `"<string>"` |
| `integer` | `System.Int64, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089` | `<int>` |
| `number` | `System.Double, mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089` | `<num> (use 3.0 not 3)` |
| `Vector2` | `MOD.Core.MODVector2, MOD.Core, Version=26.7.0.0, Culture=neutral, PublicKeyToken=null` | `{ "x": <num>, "y": <num> }` |
| `Vector3` | `MOD.Core.MODVector3, MOD.Core, Version=26.7.0.0, Culture=neutral, PublicKeyToken=null` | `{ "x": <num>, "y": <num>, "z": <num> }` |
| `Vector4` | `MOD.Core.MODVector4, MOD.Core, Version=26.7.0.0, Culture=neutral, PublicKeyToken=null` | `{ "x": <num>, "y": <num>, "z": <num>, "w": <num> }` |
| `Color` | `MOD.Core.MODColor, MOD.Core, Version=26.7.0.0, Culture=neutral, PublicKeyToken=null` | `{ "r": <0..1>, "g": <0..1>, "b": <0..1>, "a": <0..1> }` |
| `Entity` | `MOD.Core.MODEntity, MOD.Core, Version=26.7.0.0, Culture=neutral, PublicKeyToken=null` | `{ "tempEntityId": null, "IsRelative": false, "EntityId": "<entity-uuid>", "Version2": false }` |
| `Component` | `MOD.Core.Component.MODComponent, MOD.Core, Version=26.7.0.0, Culture=neutral, PublicKeyToken=null` | `{ "IsRelative": false, "ComponentId": "<entity-uuid>:<ComponentName>", "UseNested": false }` |
| `ComponentRef` | `MOD.Core.MODComponentRef, MOD.Core, Version=26.7.0.0, Culture=neutral, PublicKeyToken=null` | `{ "IsRelative": false, "ComponentId": "<entity-uuid>:<ComponentName>", "UseNested": false }` |
| `EntityRef` | `MOD.Core.MODEntityRef, MOD.Core, Version=26.7.0.0, Culture=neutral, PublicKeyToken=null` | `(verify against an existing serialized example before use)` |

