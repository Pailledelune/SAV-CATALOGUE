-- Selection client "Ma selection" (module pur, sans API info-beamer).
local M = {}
M.__index = M

function M.new(max)
    return setmetatable({max = max, list = {}}, M)
end

local function index_of(self, id)
    for i, v in ipairs(self.list) do
        if v == id then return i end
    end
    return nil
end

function M:has(id)
    return index_of(self, id) ~= nil
end

function M:remove(id)
    local i = index_of(self, id)
    if i then table.remove(self.list, i) end
end

function M:toggle(id)
    local i = index_of(self, id)
    if i then
        table.remove(self.list, i)
        return "removed"
    end
    if #self.list >= self.max then
        return "full"
    end
    self.list[#self.list + 1] = id
    return "added"
end

function M:clear()
    self.list = {}
end

function M:ids()
    local out = {}
    for i, v in ipairs(self.list) do out[i] = v end
    return out
end

function M:count()
    return #self.list
end

function M:prune(valid)
    local kept = {}
    for _, id in ipairs(self.list) do
        if valid[id] then kept[#kept + 1] = id end
    end
    self.list = kept
end

return M
