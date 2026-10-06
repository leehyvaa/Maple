-- Release system-menu overlap audit (Maker client, via maker_execute_script).
-- The published client draws friends/menu buttons in the top-right corner; MakerSystemOverlayUI shows the same
-- footprint in Maker Play only. After a Navigate's TRANSITION_DONE, run this and read maker_logs for "SYSOVERLAP".
-- Reports, in 1920x1080 reference pixels, every enabled painted sprite, non-empty text or button that intersects
-- the footprint grown by MARGIN on its left/bottom. Elements wider than WIDE or taller than TALL (header bars,
-- backgrounds, windows) are skipped because sitting under the system buttons is intended for them.
-- Caveat (2026-10-05): GetWorldCorners can report a window's authored place after runtime layout moved it
-- (UILargeScreenLayoutLogic.FitModalBelowSystemMenu, L-window rescale). Treat a HIT on such a window as
-- "check with maker_screenshot", not as proof of overlap; a zero-hit result is likewise not proof for them.
local MARGIN = 16
local WIDE, TALL = 600, 300
local icons = _EntityService:GetEntityByPath("/ui/MakerSystemOverlayUI/SystemIcons")
local overlay = _EntityService:GetEntityByPath("/ui/MakerSystemOverlayUI")
if not isvalid(icons) or not isvalid(overlay) then log_warning("SYSOVERLAP overlay missing") return end
local function rect(e)
	local c = e.UITransformComponent:GetWorldCorners()
	local x0, y0, x1, y1 = math.huge, math.huge, -math.huge, -math.huge
	for _, v in pairs(c) do
		x0 = math.min(x0, v.x) y0 = math.min(y0, v.y) x1 = math.max(x1, v.x) y1 = math.max(y1, v.y)
	end
	return { x0 = x0, y0 = y0, x1 = x1, y1 = y1 }
end
local g = rect(overlay)
local k = 1920 / math.max(0.0001, g.x1 - g.x0)
local zone = rect(icons)
zone.x0 = zone.x0 - MARGIN / k
zone.y0 = zone.y0 - MARGIN / k
local function px(r)
	return string.format("(%d,%d %dx%d)", math.floor((r.x0 - g.x0) * k), math.floor((g.y1 - r.y1) * k),
		math.floor((r.x1 - r.x0) * k), math.floor((r.y1 - r.y0) * k))
end
local function visible(e)
	local s = e.SpriteGUIRendererComponent
	if s ~= nil and s.Enable and s.Color.a > 0.05 and s.ImageRUID ~= nil and s.ImageRUID.DataId ~= "" then return true end
	local t = e.TextGUIRendererComponent
	if t ~= nil and t.Enable and t.Text ~= "" then return true end
	return e.ButtonComponent ~= nil and e.ButtonComponent.Enable
end
local out, n = {}, 0
local function walk(e)
	if not e.Enable then return end
	if e.UITransformComponent ~= nil and visible(e) then
		local r = rect(e)
		local w, h = (r.x1 - r.x0) * k, (r.y1 - r.y0) * k
		if w <= WIDE and h <= TALL and r.x1 > zone.x0 and r.x0 < zone.x1 and r.y1 > zone.y0 and r.y0 < zone.y1 then
			n += 1
			if n <= 40 then table.insert(out, "HIT " .. e.Path .. " " .. px(r)) end
		end
	end
	for _, c in ipairs(e.Children:ToTable()) do walk(c) end
end
for _, group in ipairs(_EntityService:GetEntityByPath("/ui").Children:ToTable()) do
	if group ~= overlay and group.Enable then walk(group) end
end
log("SYSOVERLAP screen=" .. tostring(_UIScreenStateLogic.CurrentLayer) .. "/" .. tostring(_UIScreenStateLogic.CurrentScreen)
	.. " zone=" .. px(zone) .. " hits=" .. tostring(n) .. "\n" .. table.concat(out, "\n"))
