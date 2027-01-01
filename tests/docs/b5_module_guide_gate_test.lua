-- Gate for docs/MODULE-GUIDE.md: every .lua file loaded by Soulcab/Soulcab.toc
-- must have an entry in docs/MODULE-GUIDE.md (a feature's files need none: its declaration is its
-- documentation, tools/features.lua), and every Soulcab/*.lua entry
-- named in docs/MODULE-GUIDE.md must exist in Soulcab/Soulcab.toc and on disk.
local T = ...
local test, ok = T.test, T.ok

local function readAll(path)
	local f = io.open(path, "rb")
	if not f then return nil end
	local s = f:read("*a")
	f:close()
	return s
end

test("docs/MODULE-GUIDE.md: matches Soulcab/Soulcab.toc", function()
	local root = T.dir .. "/.."
	local toc = readAll(root .. "/Soulcab/Soulcab.toc")
	ok(toc, "Soulcab/Soulcab.toc exists")
	local guide = readAll(root .. "/docs/MODULE-GUIDE.md")
	ok(guide, "docs/MODULE-GUIDE.md exists")
	if not toc or not guide then return end

	local tocList, tocSet = {}, {}
	for line in toc:gmatch("[^\r\n]+") do
		local trimmed = line:match("^%s*(.-)%s*$")
		if trimmed ~= "" and trimmed:sub(1, 1) ~= "#" then
			local rel = "Soulcab/" .. trimmed:gsub("\\", "/")
			if rel:match("%.lua$") and not rel:match("^Soulcab/Features/") then
				tocList[#tocList + 1] = rel
				tocSet[rel] = true
			end
		end
	end

	local guideSet = {}
	for path in guide:gmatch("Soulcab/[%w_./-]+%.lua") do
		guideSet[path] = true
	end

	local missing = {}
	for _, rel in ipairs(tocList) do
		if not guideSet[rel] then
			missing[#missing + 1] = rel
		end
	end

	local stale = {}
	for path in pairs(guideSet) do
		if not tocSet[path] then
			stale[#stale + 1] = path .. " (not in Soulcab.toc)"
		elseif not readAll(root .. "/" .. path) then
			stale[#stale + 1] = path .. " (missing on disk)"
		end
	end
	table.sort(stale)

	ok(#tocList >= 100, "Soulcab.toc lists at least 100 Lua files (got " .. #tocList .. ")")
	ok(#missing == 0, "every Soulcab.toc Lua file has an entry in docs/MODULE-GUIDE.md; missing: " .. table.concat(missing, ", "))
	ok(#stale == 0, "every Soulcab/*.lua entry in docs/MODULE-GUIDE.md exists in Soulcab.toc and on disk; stale: " .. table.concat(stale, ", "))
end)
