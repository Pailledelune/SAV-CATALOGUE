-- Machine a etats des ecrans de la borne (module pur, sans API info-beamer).
local layout = require("layout")
local selection = require("selection")

local M = {}
M.__index = M

local SUMMARY_PER_PAGE = layout.SUMMARY_PER_PAGE

function M.new(opts)
    opts = opts or {}
    local self = setmetatable({}, M)
    self.per_page = opts.per_page or 6
    self.idle_timeout = opts.idle_timeout or 90
    self.selection = selection.new(opts.selection_max or 12)
    self.model = {summary = {}, by_category = {}, idle_offers = {},
                  info_pages = {}, offer_by_id = {}, info_by_category = {}}
    self.last_activity = nil
    self.state = {screen = "idle", summary_page = 1, page = 1}
    return self
end

local function clamp(n, lo, hi)
    return math.max(lo, math.min(hi, n))
end

local function index_in(list, id)
    for i, o in ipairs(list) do
        if o.id == id then return i end
    end
    return nil
end

local function summary_pages(self)
    local m = self.model
    if m.summary_regular then
        return layout.summary_pages(#m.summary_regular, #(m.summary_special or {}))
    end
    return layout.pages(#m.summary, SUMMARY_PER_PAGE)
end

local function category_list(self, cat_id)
    return cat_id and self.model.by_category[cat_id] or nil
end

local function info_list(self, cat_id)
    local by = self.model.info_by_category
    return cat_id and by and by[cat_id] or nil
end

local function go_summary(self)
    local s = self.state
    s.screen, s.category, s.offer, s.from = "summary", nil, nil, nil
    s.page = 1
    s.summary_page = clamp(s.summary_page or 1, 1, summary_pages(self))
end

local function go_grid(self, cat_id, page)
    local s = self.state
    local list = category_list(self, cat_id)
    s.screen, s.category, s.offer = "grid", cat_id, nil
    s.page = clamp(page, 1, layout.pages(#list, self.per_page))
end

function M:set_model(model)
    self.model = model
    local s = self.state
    self.selection:prune(model.offer_by_id)
    s.summary_page = clamp(s.summary_page or 1, 1, summary_pages(self))
    local on_selection = s.screen == "selection"
    if on_selection then s.screen = s.from or "summary" end
    if s.screen == "zoom" then
        local offer = model.offer_by_id[s.offer]
        local list = category_list(self, s.category)
        if not (offer and list and index_in(list, s.offer)) then
            local cat = s.category
            list = category_list(self, cat)
            if list and #list > 0 then
                go_grid(self, cat, s.page or 1)
            else
                go_summary(self)
            end
        end
    elseif s.screen == "info" then
        local list = info_list(self, s.category)
        if not (list and index_in(list, s.offer)) then
            if list and #list > 0 then
                s.offer = list[1].id
            else
                go_summary(self)
            end
        end
    elseif s.screen == "grid" then
        local list = category_list(self, s.category)
        if not list or #list == 0 then
            go_summary(self)
        else
            s.page = clamp(s.page or 1, 1, layout.pages(#list, self.per_page))
        end
    end
    if on_selection then
        s.from, s.screen = s.screen, "selection"
    end
end

function M:action(name, arg, now)
    self.last_activity = now
    local s = self.state
    if s.screen == "idle" then
        go_summary(self)
        return
    end

    if name == "home" then
        s.summary_page = 1
        go_summary(self)
    elseif name == "open_category" then
        local list = category_list(self, arg)
        local pages = info_list(self, arg)
        if list and #list > 0 then
            go_grid(self, arg, 1)
        elseif pages and #pages > 0 then
            -- pages d'informations : visionneuse plein ecran, page par page
            s.screen, s.category, s.offer = "info", arg, pages[1].id
        end
    elseif name == "open_offer" then
        local offer = arg and self.model.offer_by_id[arg]
        local list = offer and category_list(self, offer.category)
        local i = list and index_in(list, arg)
        if i then
            if s.screen ~= "grid" or s.category ~= offer.category then
                s.page = math.ceil(i / self.per_page)
            end
            s.screen, s.category, s.offer = "zoom", offer.category, arg
        end
    elseif name == "close_offer" then
        if s.screen == "info" then
            go_summary(self)
        elseif s.screen == "zoom" then
            local list = category_list(self, s.category)
            local i = list and index_in(list, s.offer)
            if i then
                go_grid(self, s.category, math.ceil(i / self.per_page))
            else
                go_summary(self)
            end
        end
    elseif name == "prev_page" or name == "next_page" then
        if s.screen == "grid" then
            local list = category_list(self, s.category) or {}
            local d = name == "next_page" and 1 or -1
            s.page = clamp(s.page + d, 1, layout.pages(#list, self.per_page))
        end
    elseif name == "prev_offer" or name == "next_offer" then
        if s.screen == "info" then
            local list = info_list(self, s.category) or {}
            local i = index_in(list, s.offer)
            if i then
                local d = name == "next_offer" and 1 or -1
                s.offer = list[clamp(i + d, 1, #list)].id
            end
        elseif s.screen == "zoom" then
            local list = category_list(self, s.category) or {}
            local i = index_in(list, s.offer)
            if i then
                local d = name == "next_offer" and 1 or -1
                local j = clamp(i + d, 1, #list)
                s.offer = list[j].id
                s.page = math.ceil(j / self.per_page)
            end
        end
    elseif name == "show_selection" then
        if s.screen ~= "selection" then
            s.from = s.screen
            s.screen = "selection"
        end
    elseif name == "toggle_selection" then
        local id = arg
        if id == nil and s.screen == "zoom" then id = s.offer end
        if id ~= nil and self.model.offer_by_id[id] then
            self.selection:toggle(id)
        end
    elseif name == "clear_selection" then
        self.selection:clear()
    elseif name == "summary_prev" or name == "summary_next" then
        if s.screen == "summary" then
            local d = name == "summary_next" and 1 or -1
            s.summary_page = clamp(s.summary_page + d, 1, summary_pages(self))
        end
    end
end

-- Retour immediat au repos (mode nuit), selection videe.
function M:to_idle()
    local s = self.state
    s.screen, s.category, s.offer, s.from = "idle", nil, nil, nil
    self.selection:clear()
end

function M:tick(now)
    if self.state.screen ~= "idle" and self.last_activity
        and now - self.last_activity >= self.idle_timeout then
        self:to_idle()
    end
end

return M
