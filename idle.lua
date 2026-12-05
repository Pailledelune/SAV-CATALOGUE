-- Sequence du mode repos : offres aleatoires + pages d'infos intercalees.
local M = {}
M.__index = M

function M.new(rng)
    return setmetatable({
        rng = rng,
        offers = {},
        infos = {},
        info_every = 5,
        round = {},      -- offres restantes du tour en cours
        shown = 0,       -- offres montrees depuis la derniere page d'infos
        info_idx = 0,    -- derniere page d'infos montree
    }, M)
end

function M:set_content(offers, infos, info_every)
    self.offers = offers or {}
    self.infos = infos or {}
    if not info_every or info_every <= 0 then info_every = 5 end
    self.info_every = info_every
    if self.info_idx >= #self.infos then self.info_idx = 0 end
    -- tour en cours : ne garder que les offres encore presentes (par id)
    local by_id = {}
    for _, o in ipairs(self.offers) do by_id[o.id] = o end
    local kept = {}
    for _, o in ipairs(self.round) do
        if by_id[o.id] then kept[#kept + 1] = by_id[o.id] end
    end
    self.round = kept
end

-- Melange de Fisher-Yates
function M:reshuffle()
    local r = {}
    for i, o in ipairs(self.offers) do r[i] = o end
    for i = #r, 2, -1 do
        local j = self.rng(i)
        r[i], r[j] = r[j], r[i]
    end
    self.round = r
end

function M:next_info()
    self.info_idx = self.info_idx % #self.infos + 1
    self.shown = 0
    return {kind = "info", offer = self.infos[self.info_idx]}
end

function M:next()
    local has_offers = #self.offers > 0
    local has_infos = #self.infos > 0
    if not has_offers and not has_infos then
        return {kind = "welcome"}
    end
    if not has_offers then
        return self:next_info()
    end
    if has_infos and self.shown >= self.info_every then
        return self:next_info()
    end
    if #self.round == 0 then self:reshuffle() end
    local o = table.remove(self.round)
    self.shown = self.shown + 1
    return {kind = "offer", offer = o}
end

return M
