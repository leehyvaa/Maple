-- Runtime UI layout audit (Maker client, via maker_execute_script).
-- Replace ROOT with the screen root path, run, then read maker_logs(kind="normal") for "AUDIT".
-- Reports, in 1920x1080 reference pixels, every visible element whose rect leaves the nearest
-- visible ancestor panel (sprite with alpha > 0) by more than TOL, and texts whose single-line
-- preferred width exceeds their rect without BestFit.
local ROOT = "/ui/QuestAchievementUI/ScreenRoot"
local TOL = 3
local root = _EntityService:GetEntityByPath(ROOT)
local group = _EntityService:GetEntityByPath(string.match(ROOT, "^(/ui/[^/]+)"))
local function rect(e)
	local c = e.UITransformComponent:GetWorldCorners()
	local x0, y0, x1, y1 = math.huge, math.huge, -math.huge, -math.huge
	for _, v in pairs(c) do
		x0 = math.min(x0, v.x) y0 = math.min(y0, v.y) x1 = math.max(x1, v.x) y1 = math.max(y1, v.y)
	end
	return { x0 = x0, y0 = y0, x1 = x1, y1 = y1 }
end
local g = rect(group)
local k = 1920 / math.max(0.0001, g.x1 - g.x0)
local function px(r) return string.format("(%d,%d %dx%d)", math.floor((r.x0 - g.x0) * k), math.floor((g.y1 - r.y1) * k), math.floor((r.x1 - r.x0) * k), math.floor((r.y1 - r.y0) * k)) end
local function painted(e)
	local s = e.SpriteGUIRendererComponent
	return s ~= nil and s.Enable and s.Color.a > 0.05 and s.ImageRUID ~= nil and s.ImageRUID.DataId ~= ""
end
local function rel(e) return string.sub(e.Path, #ROOT + 2) end
local out, n = {}, 0
local function walk(e, panels)
	if not e.Enable then return end
	local r = rect(e)
	local tx = e.TextGUIRendererComponent
	local visible = painted(e) or (tx ~= nil and tx.Enable and tx.Text ~= "")
	local parent = panels[#panels]
	if visible and parent ~= nil and parent.e ~= e then
		local p = parent.r
		local dl, dr = (p.x0 - r.x0) * k, (r.x1 - p.x1) * k
		local db, dt = (p.y0 - r.y0) * k, (r.y1 - p.y1) * k
		if dl > TOL or dr > TOL or db > TOL or dt > TOL then
			n += 1
			if n <= 60 then
				table.insert(out, string.format("OUT %s %s in %s L%d R%d T%d B%d", rel(e), px(r), rel(parent.e), math.floor(dl), math.floor(dr), math.floor(dt), math.floor(db)))
			end
		end
	end
	if tx ~= nil and tx.Enable and tx.Text ~= "" and not tx.BestFit then
		local width = tx:GetPreferredWidth(tx:GetLocalizedText()) - tx.Padding.left - tx.Padding.right
		local avail = (r.x1 - r.x0) * k
		if width > avail + 4 and not string.find(tx:GetLocalizedText(), "\n") then
			n += 1
			if n <= 60 then table.insert(out, string.format("TEXT %s need%d have%d \"%s\"", rel(e), math.floor(width), math.floor(avail), string.sub(tx:GetLocalizedText(), 1, 30))) end
		end
	end
	local next = panels
	if painted(e) and (r.x1 - r.x0) * k >= 120 and (r.y1 - r.y0) * k >= 60 then
		next = {}
		for _, v in ipairs(panels) do table.insert(next, v) end
		table.insert(next, { e = e, r = r })
	end
	for _, c in ipairs(e.Children:ToTable()) do walk(c, next) end
end
walk(root, {})
log("AUDIT " .. ROOT .. " issues=" .. tostring(n) .. "\n" .. table.concat(out, "\n"))
