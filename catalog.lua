-- Catalogue côté borne : config.json + date du jour -> modèle affiché.
local M = {}

-- Categorie automatique des nouveautes (offres ajoutees depuis moins de new_days jours)
M.NEW_ID = "__nouveautes__"
M.NEW_NAME = "NOUVEAUTÉS"

-- Jours depuis 1970-01-01 (days-from-civil), nil si la chaîne est invalide.
function M.date_ordinal(s)
    if type(s) ~= "string" then return nil end
    local y, m, d = s:match("^(%d%d%d%d)-(%d%d)-(%d%d)$")
    if not y then return nil end
    y, m, d = tonumber(y), tonumber(m), tonumber(d)
    if m < 1 or m > 12 or d < 1 or d > 31 then return nil end
    if m <= 2 then y = y - 1 end
    local era = math.floor(y / 400)
    local yoe = y - era * 400
    local mp = (m + 9) % 12
    local doy = math.floor((153 * mp + 2) / 5) + d - 1
    local doe = yoe * 365 + math.floor(yoe / 4) - math.floor(yoe / 100) + doy
    return era * 146097 + doe - 719468
end

local function code_number(code)
    local digits = tostring(code or ""):match("(%d+)$")
    return digits and tonumber(digits) or -1
end

function M.build(config, clock)
    local model = {
        summary = {}, by_category = {}, idle_offers = {},
        info_pages = {}, offer_by_id = {}, info_by_category = {},
        summary_regular = {}, summary_special = {},
    }
    local new_days = tonumber(config.new_days) or 7
    local valid = clock and clock.valid and true or false
    local today = valid and clock.today or nil
    local today_ord = today and M.date_ordinal(today) or nil

    local cats, order = {}, {}
    for _, c in ipairs(config.categories or {}) do
        cats[c.id] = c
        order[#order + 1] = c
        if c.kind == "offers" then model.by_category[c.id] = {} end
        if c.kind == "info" then model.info_by_category[c.id] = {} end
    end

    local seq = {}
    for i, o in ipairs(config.offers or {}) do
        local c = cats[o.category]
        local expired = valid and o.ends and o.ends ~= "" and today >= o.ends
        if c and not expired then
            local is_new = false
            if today_ord then
                local added = M.date_ordinal(o.added)
                is_new = added ~= nil and today_ord - added < new_days
            end
            local item = { id = o.id, code = o.code, asset = o.asset,
                           category = o.category, is_new = is_new,
                           added_ord = M.date_ordinal(o.added) or -1 }
            seq[item] = i
            model.offer_by_id[o.id] = item
            local in_idle = c.in_idle ~= false
            if c.kind == "info" then
                if in_idle then model.info_pages[#model.info_pages + 1] = item end
                local pages = model.info_by_category[c.id]
                pages[#pages + 1] = item
            elseif c.kind == "offers" then
                local list = model.by_category[c.id]
                list[#list + 1] = item
                if in_idle then model.idle_offers[#model.idle_offers + 1] = item end
            end
        end
    end

    local function newest_first(a, b)
        local na, nb = code_number(a.code), code_number(b.code)
        if na ~= nb then return na > nb end
        return seq[a] < seq[b]
    end
    for _, list in pairs(model.by_category) do table.sort(list, newest_first) end

    -- Nouveautes : toutes categories confondues, la plus recemment ajoutee d'abord
    local news = {}
    if config.new_category ~= false and new_days > 0 then
        for _, c in ipairs(order) do
            if c.kind == "offers" and c.on_summary ~= false then
                for _, item in ipairs(model.by_category[c.id]) do
                    if item.is_new then news[#news + 1] = item end
                end
            end
        end
        table.sort(news, function(a, b)
            if a.added_ord ~= b.added_ord then return a.added_ord > b.added_ord end
            return seq[a] > seq[b]
        end)
    end
    if #news > 0 then
        local name = config.new_category_name
        if type(name) ~= "string" or name == "" then name = M.NEW_NAME end
        model.by_category[M.NEW_ID] = news
        model.summary[1] = { id = M.NEW_ID, name = name, count = #news, auto = true,
                             kind = "offers",
                             show_name = config.new_category_show_name ~= false,
                             show_count = config.new_category_show_count ~= false }
    end

    for _, c in ipairs(order) do
        -- pages d'informations : au sommaire seulement si la case est cochee
        local list
        if c.kind == "offers" and c.on_summary ~= false then
            list = model.by_category[c.id]
        elseif c.kind == "info" and c.on_summary == true then
            list = model.info_by_category[c.id]
        end
        if list and #list > 0 then
            model.summary[#model.summary + 1] =
                { id = c.id, name = c.name, tile = c.tile, count = #list, kind = c.kind,
                  show_name = c.show_name ~= false, show_count = c.show_count ~= false }
        end
    end
    -- tuiles speciales (NOUVEAUTES, pages d'informations) : epinglees en bas
    -- au centre du sommaire, sauf si l'option est decochee
    local pin = config.summary_specials_bottom ~= false
    for _, e in ipairs(model.summary) do
        if pin and (e.auto or e.kind == "info") then
            model.summary_special[#model.summary_special + 1] = e
        else
            model.summary_regular[#model.summary_regular + 1] = e
        end
    end
    return model
end

return M
