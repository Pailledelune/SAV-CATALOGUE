-- Borne SAV : catalogue tactile des offres d'occasion (ecran 1920x1080 paysage).
-- Relie les modules purs (catalog, layout, gesture, idle, app) au rendu
-- info-beamer ; les aides de dessin sont dans ui.lua.
util.no_globals()

local json = require "json"
local catalog = require "catalog"
local layout = require "layout"
local gesture = require "gesture"
local idle = require "idle"
local app = require "app"
local ui = require "ui"

local C = ui.C
local Z = layout.ZONES

local TILE_STRIP_H = 44     -- bande du nom en bas des tuiles du sommaire
local FADE = 0.5            -- fondu entre elements du repos (s)
local IDLE_WAIT_MAX = 3     -- attente max d'une image du repos pas prete (s)
local BANNER_PERIOD = 6     -- changement de message du bandeau (s)
local ARROW_W = 130
local TOP = Z.content[2]    -- bas de la barre du haut (70)
-- grille du sommaire : 850 px de haut centres sous la barre (tuiles 260x197)
local GRID_BOX = {ARROW_W, 100, 1920 - ARROW_W, 950}
local ZOOM_IMG = {ARROW_W, TOP, 1390, 980}
local ZOOM_NEXT = {1390, TOP, 1520, 980}
local ZOOM_PANEL_X1, ZOOM_PANEL_X2 = 1535, 1905
local SEL_BOX = {40, TOP + 15, 1880, 880}
local SEL_BAR = {40, 890, 1880, 970}

local screen = ui.VirtualScreen(1920, 1080)
screen.update()

-- Plafond bas : sans vignettes (pas de Pillow) la grille affiche des images
-- pleines 1440x1080 (~6 Mo de texture chacune). Une image inutilisee depuis
-- ~5 s (300 trames) est liberee quel que soit le nombre.
local images = ui.ImageCache(12, 300)

-- os peut etre absent du bac a sable : graine tiree de sys.now() a defaut
if not pcall(function() math.randomseed(os.time()) end) then
    math.randomseed(math.floor(sys.now() * 1000))
end

local config = {}
local have_config = false
local clock = {valid = false, today = "", hhmm = "", night = false}
local thumbs, thumbs_key = {}, nil
local cat_names = {}
local model = catalog.build({}, clock)
local model_key
local a = app.new{}
local app_key
local queue = idle.new(math.random)
local g = gesture.new{threshold = 40}
local touch_down = false
local regions, actions = {}, {}
local last_screen
local slide = {}

local function num(v, default)
    v = tonumber(v)
    if v and v > 0 then return v end
    return default
end

local function grid_dims()
    return math.floor(num(config.grid_cols, 3)), math.floor(num(config.grid_rows, 2))
end

local function per_page()
    local cols, rows = grid_dims()
    return cols * rows
end

local function asset_name(asset)
    if type(asset) == "table" then return asset.asset_name end
    if type(asset) == "string" then return asset end
    return nil
end

-- "fallback.jpg" = pas d'image (tuiles de categorie, bandeau)
local function has_image(asset)
    local n = asset_name(asset)
    return n ~= nil and n ~= "" and n ~= "fallback.jpg"
end

local function thumb_file(asset)
    local n = asset_name(asset)
    if not n then return nil end
    return thumbs[n] or n
end

-- texte du badge des nouveautes (modifiable dans les reglages)
local function badge_text()
    local t = config.new_badge_text
    if type(t) ~= "string" or t == "" then return "Nouveau" end
    return t
end

local function add_region(rect, action, arg)
    local id = #regions + 1
    regions[id] = {id = id, rect = rect}
    actions[id] = {action, arg}
end

---------------------------------------------------------------- repos

local function slide_valid(item)
    return item and (item.kind == "welcome" or model.offer_by_id[item.offer.id] ~= nil)
end

-- Apres un changement de modele : nouvel element a venir, et passage
-- immediat au suivant si l'element affiche n'existe plus.
local function slide_refresh()
    if not slide.cur then return end
    slide.nxt = queue:next()
    if not slide_valid(slide.cur) or slide.cur.kind == "welcome" then
        slide.started = -math.huge
    end
end

local function slide_file(item)
    if item and item.kind ~= "welcome" then return asset_name(item.offer.asset) end
    return nil
end

local function slide_ready(item)
    local file = slide_file(item)
    if not file then return true end
    return images.ready(file) ~= nil or images.failed(file)
end

-- Plein ecran (repos) : l'offre 4:3 occupe le centre de la zone 1920x980 ;
-- le badge « Nouveau » et le code vont dans les bandes laterales, sans
-- empieter sur l'image. Taille reduite si le texte est trop large.
local IDLE_BAND = math.floor((1920 - 980 * 4 / 3) / 2)   -- ~306 px
local IDLE_TAG_MAX = 44
local function band_tag_size(text)
    local size = IDLE_TAG_MAX
    while size > 20 and ui.font:width(text, size) + 2 * math.floor(size * 0.35) > IDLE_BAND - 40 do
        size = size - 2
    end
    return size
end

local function header_title()
    local t = config.header_title
    if type(t) ~= "string" or t == "" then return "Nos offres d'occasion" end
    return t
end

local function draw_slide(item, alpha)
    local box = Z.idle
    if item.kind == "welcome" then
        ui.text_center({0, 300, 1920, 450}, header_title(), 110, C.text, alpha)
        if config.banner_name and config.banner_name ~= "" then
            ui.text_center({0, 470, 1920, 560}, config.banner_name, 60, C.grey, alpha)
        end
        return
    end
    local o = item.offer
    if item.kind == "info" then
        ui.image(images, asset_name(o.asset), box, alpha, nil, box[3] - box[1], box[4] - box[2])
        return
    end
    local file = asset_name(o.asset)
    if not images.ready(file) and images.ready(thumb_file(o.asset)) then
        file = thumb_file(o.asset)
    end
    ui.image(images, file, box, alpha, o.code)
    if o.code and o.code ~= "" then
        ui.tag(1900, 20, o.code, band_tag_size(o.code), C.dark, C.white, "right", alpha)
    end
    if o.is_new then
        ui.tag(20, 20, badge_text(), band_tag_size(badge_text()), C.new, C.white, "left", alpha)
    end
end

local function draw_idle(now)
    if not slide.cur then
        slide.prev = nil
        slide.cur = queue:next()
        slide.nxt = queue:next()
        slide.started, slide.fade_start = now, now
    end
    local dur = num(config.idle_duration, 8)
    local elapsed = now - slide.started
    if elapsed >= dur and (slide_ready(slide.nxt) or elapsed >= dur + IDLE_WAIT_MAX) then
        slide.prev, slide.cur, slide.nxt = slide.cur, slide.nxt, queue:next()
        slide.started, slide.fade_start = now, now
    end
    -- precharge de l'element suivant
    local nf = slide_file(slide.nxt)
    if nf then images.get(nf) end

    local p = math.min(1, math.max(0, (now - slide.fade_start) / FADE))
    if slide.prev and p < 1 then
        draw_slide(slide.prev, 1 - p)
    else
        slide.prev = nil
    end
    draw_slide(slide.cur, p)
    -- l'invitation a toucher est dans le bandeau (draw_banner)
end

---------------------------------------------------------------- modele

local function ensure_app()
    local opts = {
        per_page = per_page(),
        idle_timeout = num(config.idle_timeout, 90),
        selection_max = math.floor(num(config.selection_max, 12)),
    }
    local key = opts.per_page .. "/" .. opts.idle_timeout .. "/" .. opts.selection_max
    if key ~= app_key then
        app_key = key
        a = app.new(opts)
    end
end

local function rebuild()
    model = catalog.build(config, clock)
    model_key = tostring(clock.valid) .. "/" .. clock.today
    a:set_model(model)
    queue:set_content(model.idle_offers, model.info_pages, math.floor(num(config.info_every, 5)))
    slide_refresh()
end

---------------------------------------------------------------- en-tete, fleches

local function draw_header(title, page_text, back)
    ui.rect(Z.header, C.white)
    if back then
        local r = {12, 8, 300, 62}
        ui.button(r, "Sommaire", 32, C.button)
        add_region({0, 0, 315, TOP}, "home")
    end
    ui.text_center({330, 0, 1290, TOP}, title or "", 42, C.text)
    if page_text then
        local size = 30
        local w = ui.font:width(page_text, size)
        ui.text(1515 - w, TOP / 2 - size / 2, page_text, size, C.grey)
    end
    local sel = {1540, 8, 1908, 62}
    ui.button(sel, "Ma sélection (" .. a.selection:count() .. ")", 32, C.accent)
    add_region({1530, 0, 1920, TOP}, "show_selection")
end

local function draw_arrow(r, dir, action)
    ui.rect(r, C.dark, 0.12)
    ui.arrow(r, dir, C.text)
    add_region(r, action)
end

local function draw_side_arrows(page, pages, prev_action, next_action)
    if page > 1 then
        draw_arrow({0, TOP, ARROW_W, 980}, "left", prev_action)
    end
    if page < pages then
        draw_arrow({1920 - ARROW_W, TOP, 1920, 980}, "right", next_action)
    end
end

---------------------------------------------------------------- vignettes

local function draw_offer_tile(o, r)
    ui.rect(r, C.tile)
    ui.image(images, thumb_file(o.asset), r, 1, o.code)
    if o.code and o.code ~= "" then
        ui.tag(r[3] - 8, r[2] + 8, o.code, 34, C.dark, C.white, "right")
    end
    if o.is_new then
        ui.tag(r[1] + 8, r[2] + 8, badge_text(), 30, C.new, C.white, "left")
    end
end

local function draw_category_tile(cat, r, index)
    local label = layout.tile_label(cat.name, cat.count,
                                    config.tile_show_name ~= false, config.tile_show_count ~= false)
    -- sans intitule, pas de bande : le visuel occupe toute la tuile
    local strip = {r[1], r[4] - (label and TILE_STRIP_H or 0), r[3], r[4]}
    if has_image(cat.tile) then
        ui.rect(r, C.dark)
        ui.image(images, thumb_file(cat.tile), r, 1, nil, r[3] - r[1], r[4] - r[2], true)
    else
        local colors = ui.TILE_COLORS
        -- tuile automatique des nouveautes : couleur du badge « Nouveau »
        ui.rect(r, cat.auto and C.new or colors[(index - 1) % #colors + 1])
        ui.text_wrap_center({r[1], r[2], r[3], strip[2]}, cat.name or "", 40, 22, C.white)
    end
    if label then
        ui.rect(strip, C.white)
        ui.text_center(strip, label, 24, C.text)
    end
end

---------------------------------------------------------------- ecrans

local function draw_summary()
    local s = a.state
    local regular, special = model.summary_regular or model.summary, model.summary_special or {}
    local pages = layout.summary_pages(#regular, #special)
    local placed = layout.summary_layout(regular, special, s.summary_page, GRID_BOX)
    if #placed == 0 then
        ui.text_center(Z.content, "Aucune offre pour le moment", 60, C.text)
    end
    -- couleur d'une tuile sans image : selon son rang dans le sommaire
    local rank = {}
    for i, cat in ipairs(model.summary) do rank[cat.id] = i end
    for _, e in ipairs(placed) do
        draw_category_tile(e.item, e.rect, rank[e.item.id] or 1)
        add_region(e.rect, "open_category", e.item.id)
    end
    draw_side_arrows(s.summary_page, pages, "summary_prev", "summary_next")
    local page_text
    if pages > 1 then page_text = "Page " .. s.summary_page .. " / " .. pages end
    draw_header(header_title(), page_text, false)
end

local function draw_grid()
    local s = a.state
    local list = model.by_category[s.category] or {}
    local pp = per_page()
    local pages = layout.pages(#list, pp)
    local cols, rows = grid_dims()
    local cells = layout.grid(cols, rows, GRID_BOX)
    for i, o in ipairs(layout.page_slice(list, pp, s.page)) do
        draw_offer_tile(o, cells[i])
        add_region(cells[i], "open_offer", o.id)
    end
    -- precharge des pages voisines, seulement s'il existe des vignettes
    for _, p in ipairs({s.page - 1, s.page + 1}) do
        for _, o in ipairs(layout.page_slice(list, pp, p)) do
            local n = asset_name(o.asset)
            if n and thumbs[n] then images.get(thumbs[n]) end
        end
    end
    draw_side_arrows(s.page, pages, "prev_page", "next_page")
    draw_header(cat_names[s.category], "Page " .. s.page .. " / " .. pages, true)
end

local function draw_zoom()
    local s = a.state
    local o = model.offer_by_id[s.offer]
    local list = model.by_category[s.category] or {}
    draw_header(cat_names[s.category], nil, true)
    if not o then return end
    local index
    for i, item in ipairs(list) do
        if item.id == o.id then index = i end
    end

    local full = asset_name(o.asset)
    if images.ready(full) or not images.ready(thumb_file(o.asset)) then
        ui.image(images, full, ZOOM_IMG, 1, o.code)
    else
        ui.image(images, thumb_file(o.asset), ZOOM_IMG, 1, o.code)
    end

    if index and index > 1 then
        draw_arrow({0, TOP, ARROW_W, 980}, "left", "prev_offer")
    end
    if index and index < #list then
        draw_arrow(ZOOM_NEXT, "right", "next_offer")
    end

    local x1, x2 = ZOOM_PANEL_X1, ZOOM_PANEL_X2
    ui.text_center({x1, 140, x2, 280}, o.code or "", 110, C.text)
    if o.is_new then
        local w = ui.font:width(badge_text(), 40) + 28
        ui.tag(x1 + ((x2 - x1) - w) / 2, 300, badge_text(), 40, C.new, C.white, "left")
    end

    local sel = a.selection
    local label, bg
    if sel:has(o.id) then
        label, bg = "Retirer de ma sélection", C.button
    elseif sel:count() >= sel.max then
        label, bg = "Sélection pleine (" .. sel.max .. ")", C.grey
    else
        label, bg = "Ajouter à ma sélection", C.accent
    end
    local toggle = {x1, 430, x2, 550}
    ui.button(toggle, label, 36, bg)
    add_region(toggle, "toggle_selection", o.id)

    local close = {x1, 830, x2, 950}
    ui.button(close, "Fermer", 40, C.button)
    add_region(close, "close_offer")
end

-- Pages d'informations ouvertes depuis le sommaire : une page a la fois,
-- fleches / glissement pour passer a la suivante.
local function draw_info()
    local s = a.state
    local list = (model.info_by_category or {})[s.category] or {}
    local index
    for i, item in ipairs(list) do
        if item.id == s.offer then index = i end
    end
    local o = index and list[index]
    if o then
        local box = {ARROW_W, TOP, 1920 - ARROW_W, 980}
        ui.image(images, asset_name(o.asset), box, 1, nil, 1920, 980)
    end
    draw_side_arrows(index or 1, #list, "prev_offer", "next_offer")
    local page_text
    if #list > 1 then page_text = "Page " .. (index or 1) .. " / " .. #list end
    draw_header(cat_names[s.category], page_text, true)
end

local function draw_selection()
    local ids = a.selection:ids()
    local max = a.selection.max
    local rows = math.max(3, math.ceil(max / 4))
    local cells = layout.grid(4, rows, SEL_BOX)
    if #ids == 0 then
        ui.text_center(Z.content, "Votre sélection est vide", 60, C.text)
    end
    for i, id in ipairs(ids) do
        local o = model.offer_by_id[id]
        local r = cells[i]
        if o and r then
            draw_offer_tile(o, r)
            add_region(r, "open_offer", id)
            local btn = {r[1], r[4] - 56, r[3], r[4]}
            ui.button(btn, "Retirer", 32, C.button)
            add_region(btn, "toggle_selection", id)
        end
    end
    ui.text(SEL_BAR[1] + 20, SEL_BAR[2] + 18, "Montrez cet écran à un vendeur du SAV", 46, C.text)
    if #ids > 0 then
        local clear = {SEL_BAR[3] - 300, SEL_BAR[2], SEL_BAR[3], SEL_BAR[4]}
        ui.button(clear, "Vider", 40, C.button)
        add_region(clear, "clear_selection")
    end
    draw_header("Ma sélection", nil, true)
end

---------------------------------------------------------------- bandeau

local IDLE_HINT = "Touchez l'écran pour découvrir nos offres"

-- Au repos, l'invitation a toucher remplace les messages qui alternent.
local function draw_banner(now, idle_screen)
    local b = Z.banner
    -- "transparent" : pas de fond, l'image PNG garde sa couche alpha sur le blanc
    local dark = config.banner_background == "dark"
    local fg = dark and C.white or C.text
    if dark then ui.rect(b, C.dark) end
    if config.banner_mode == "image" and has_image(config.banner_image) then
        ui.image(images, asset_name(config.banner_image), b, 1, nil, b[3] - b[1], b[4] - b[2])
        return
    end
    local x = 20
    if has_image(config.banner_logo) then
        local img, w, h = images.ready(asset_name(config.banner_logo))
        if img then
            local x1, y1, x2, y2 = layout.fit(w, h, {20, b[2] + 10, 320, b[4] - 10})
            img:draw(x1, y1, x2, y2)
            x = x2 + 25
        end
    end
    local name = config.banner_name or ""
    if name ~= "" then
        ui.text(x, b[2] + 30, name, 40, fg)
        x = x + ui.font:width(name, 40) + 40
    end
    local right = 1900
    if clock.valid and clock.hhmm ~= "" then
        local size = 52
        local w = ui.font:width(clock.hhmm, size)
        right = 1900 - w
        ui.text(right, b[2] + 50 - size / 2, clock.hhmm, size, fg)
        right = right - 30
    end
    local msgs = {}
    for _, m in ipairs(config.banner_messages or {}) do
        if type(m) == "table" and m.text and m.text ~= "" then msgs[#msgs + 1] = m.text end
    end
    if idle_screen then msgs = {IDLE_HINT} end
    if #msgs > 0 and right > x then
        local msg = msgs[math.floor(now / BANNER_PERIOD) % #msgs + 1]
        ui.text_center({x, b[2], right, b[4]}, msg, 40, fg)
    end
end

---------------------------------------------------------------- contacts

local SWIPES = {
    summary = {left = "summary_next", right = "summary_prev"},
    grid = {left = "next_page", right = "prev_page"},
    zoom = {left = "next_offer", right = "prev_offer"},
    info = {left = "next_offer", right = "prev_offer"},
}

local function dispatch(ev, now)
    if ev.type == "tap" then
        local id = layout.hit(regions, ev.x, ev.y)
        if id then
            a:action(actions[id][1], actions[id][2], now)
            return
        end
    elseif ev.type == "swipe" then
        local map = SWIPES[a.state.screen]
        if map then
            a:action(map[ev.dir], nil, now)
            return
        end
    end
    a:action("touch", nil, now)
end

-- curseur affiche quand la derniere entree vient d'une souris
local CURSOR_HIDE_AFTER = 30
local pointer = {mouse = false, x = 0, y = 0, at = -math.huge}

local function draw_cursor(now)
    if not pointer.mouse or now - pointer.at > CURSOR_HIDE_AFTER then return end
    local x, y = pointer.x, pointer.y
    ui.rect({x - 2, y - 2, x + 18, y + 18}, C.dark)
    ui.rect({x, y, x + 16, y + 16}, C.white)
end

local function on_touch(t)
    if clock.night then
        touch_down = false
        g = gesture.new{threshold = 40}
        return
    end
    local now = sys.now()
    local x, y
    if t.virtual then
        -- telecommande du tableau de bord : deja en coordonnees 1920x1080
        x, y = t.x or 0, t.y or 0
    else
        x, y = screen.unproject(t.x or 0, t.y or 0)
    end
    pointer.mouse = t.mouse and true or false
    if pointer.mouse and (x ~= pointer.x or y ~= pointer.y or t.down) then
        pointer.at = now
    end
    pointer.x, pointer.y = x, y
    local was_down = touch_down
    touch_down = t.down and true or false
    local ev = g:update(touch_down, x, y)
    if a.state.screen == "idle" then
        -- au repos, tout contact relache ouvre le sommaire
        if was_down and not touch_down then a:action("touch", nil, now) end
        return
    end
    if ev then
        dispatch(ev, now)
    elseif was_down and not touch_down then
        a:action("touch", nil, now)
    end
end

util.data_mapper{
    ["event/touch"] = function(raw)
        on_touch(json.decode(raw))
    end,
    ["clock"] = function(raw)
        local c = json.decode(raw)
        clock = {
            valid = c.valid and true or false,
            today = c.today or "",
            hhmm = c.hhmm or "",
            night = c.night and true or false,
        }
        if have_config and tostring(clock.valid) .. "/" .. clock.today ~= model_key then
            rebuild()
        end
    end,
}

util.json_watch("thumbs.json", function(t)
    if type(t) ~= "table" then t = {} end
    local keys = {}
    for k, v in pairs(t) do keys[#keys + 1] = tostring(k) .. "=" .. tostring(v) end
    table.sort(keys)
    local key = table.concat(keys, "\n")
    if key == thumbs_key then return end -- fichier reecrit a l'identique
    thumbs_key, thumbs = key, t
    images.flush()
end)

util.json_watch("config.json", function(c)
    config = c
    have_config = true
    ui.set_font(asset_name(c.font))
    cat_names = {}
    for _, cat in ipairs(c.categories or {}) do cat_names[cat.id] = cat.name end
    local new_name = c.new_category_name
    if type(new_name) ~= "string" or new_name == "" then new_name = catalog.NEW_NAME end
    cat_names[catalog.NEW_ID] = new_name
    ensure_app()
    rebuild()
end)

---------------------------------------------------------------- rendu

function node.render()
    local now = sys.now()
    regions, actions = {}, {}
    if clock.night then
        gl.clear(0, 0, 0, 1)
        -- ecran noir ; la borne repart du repos le lendemain
        if a.state.screen ~= "idle" then a:to_idle() end
        if last_screen ~= "night" then images.flush() end
        last_screen = "night"
        slide.cur = nil
        return
    end
    -- fond blanc uniforme (y compris derriere le bandeau transparent)
    gl.clear(1, 1, 1, 1)
    screen.setup()
    a:tick(now)
    local scr = a.state.screen
    if scr == "idle" and last_screen ~= "idle" then slide.cur = nil end
    last_screen = scr

    if scr == "idle" then
        draw_idle(now)
    else
        if scr == "summary" then
            draw_summary()
        elseif scr == "grid" then
            draw_grid()
        elseif scr == "zoom" then
            draw_zoom()
        elseif scr == "info" then
            draw_info()
        elseif scr == "selection" then
            draw_selection()
        end
    end
    draw_banner(now, scr == "idle")
    draw_cursor(now)
    images.end_frame()
end
