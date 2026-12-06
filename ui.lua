-- Aides de dessin de la borne : ecran virtuel, cache d'images, texte, boutons.
-- Ce module utilise l'API info-beamer (gl, resource, sys) : il n'est PAS pur.
local layout = require "layout"
local evict = require "evict"

local M = {}

M.C = {
    dark = {0.11, 0.13, 0.17},
    light = {0.93, 0.94, 0.95},
    white = {1, 1, 1},
    text = {0.10, 0.10, 0.12},
    grey = {0.55, 0.57, 0.60},
    tile = {0.80, 0.81, 0.83},
    button = {0.25, 0.28, 0.33},
    accent = {0.00, 0.36, 0.67},
    new = {0.85, 0.18, 0.10},
    black = {0, 0, 0},
}

-- Couleurs des tuiles de categorie sans image.
M.TILE_COLORS = {
    {0.00, 0.36, 0.67}, {0.82, 0.38, 0.05}, {0.13, 0.52, 0.30},
    {0.50, 0.22, 0.58}, {0.70, 0.15, 0.20}, {0.10, 0.45, 0.50},
}

-- Police : option "font" du node.json (defaut "DejaVuSans.ttf", incluse
-- dans le package, licence DejaVuSans-LICENSE.txt). Chargement protege : sans police lisible, le texte
-- n'est pas dessine mais le rendu continue.
local DEFAULT_FONT = "DejaVuSans.ttf"
local NO_FONT = {
    width = function() return 0 end,
    write = function() return 0 end,
}
local font_name

M.font = NO_FONT

function M.set_font(name)
    if type(name) ~= "string" or name == "" then name = DEFAULT_FONT end
    if name == font_name then return end
    local ok, font = pcall(resource.load_font, name)
    if ok and font then
        M.font, font_name = font, name
    else
        print("police illisible", name, font)
        if name ~= DEFAULT_FONT then M.set_font(DEFAULT_FONT) end
    end
end

M.set_font(DEFAULT_FONT)

-- Ecran virtuel 1920x1080 mis a l'echelle (sans deformation, bandes noires)
-- sur la resolution native. Rotation fixee a 0.
function M.VirtualScreen(virtual_w, virtual_h)
    local scale, ox, oy = 1, 0, 0

    local function update()
        gl.setup(NATIVE_WIDTH, NATIVE_HEIGHT)
        scale = math.min(NATIVE_WIDTH / virtual_w, NATIVE_HEIGHT / virtual_h)
        ox = math.floor((NATIVE_WIDTH - virtual_w * scale) / 2)
        oy = math.floor((NATIVE_HEIGHT - virtual_h * scale) / 2)
    end

    local function setup()
        gl.translate(ox, oy)
        gl.scale(scale, scale)
    end

    -- coordonnees natives (contact) -> coordonnees virtuelles
    local function unproject(x, y)
        return math.floor((x - ox) / scale), math.floor((y - oy) / scale)
    end

    return {update = update, setup = setup, unproject = unproject}
end

-- Cache LRU d'images (d'apres ImageLRU du Touch Player) : une image demandee
-- pendant une trame est conservee ; une image inutilisee depuis max_age trames
-- est liberee, et au-dela de max_cached les images non utilisees pendant la
-- trame sont liberees, les plus anciennes d'abord (politique : evict.lua).
function M.ImageCache(max_cached, max_age)
    local RETRY = 10 -- secondes avant de reessayer un fichier en erreur
    local entries, count, frame = {}, 0, 0

    local function dispose(file)
        local e = entries[file]
        if e.img then e.img:dispose() end
        entries[file] = nil
        count = count - 1
    end

    local function get(file)
        if not file or file == "" then return nil end
        local e = entries[file]
        if e and not e.img and sys.now() - e.failed > RETRY then
            dispose(file)
            e = nil
        end
        if not e then
            local ok, img = pcall(resource.load_image, file)
            if ok then
                e = {img = img}
            else
                print("image illisible", file, img)
                e = {failed = sys.now()}
            end
            entries[file] = e
            count = count + 1
        end
        e.used = frame
        return e.img
    end

    -- image chargee, largeur, hauteur ; nil si pas prete ou en erreur
    local function ready(file)
        local img = get(file)
        if not img then return nil end
        local state, w, h = img:state()
        if state == "loaded" and w and h then return img, w, h end
        return nil
    end

    -- vrai si le fichier ne sera jamais pret (erreur de chargement)
    local function failed(file)
        local img = get(file)
        if not img then return true end
        return img:state() == "error"
    end

    local function end_frame()
        local used = {}
        for file, e in pairs(entries) do used[file] = e.used end
        for _, file in ipairs(evict.select(used, frame, max_cached, max_age)) do
            dispose(file)
        end
        frame = frame + 1
    end

    local function flush()
        for file in pairs(entries) do dispose(file) end
    end

    return {get = get, ready = ready, failed = failed,
            end_frame = end_frame, flush = flush}
end

local textures = {}
function M.rect(r, c, alpha)
    local key = c[1] .. "," .. c[2] .. "," .. c[3]
    local tex = textures[key]
    if not tex then
        tex = resource.create_colored_texture(c[1], c[2], c[3], 1)
        textures[key] = tex
    end
    tex:draw(r[1], r[2], r[3], r[4], alpha or 1)
end

-- Taille de police reduite jusqu'a ce que le texte tienne dans max_w.
function M.fit_size(text, size, max_w)
    while size > 16 and M.font:width(text, size) > max_w do
        size = size - 2
    end
    return size
end

function M.text(x, y, text, size, c, alpha)
    return M.font:write(x, y, text, size, c[1], c[2], c[3], alpha or 1)
end

-- Texte centre dans r (reduit si trop large).
function M.text_center(r, text, size, c, alpha)
    local bw, bh = r[3] - r[1], r[4] - r[2]
    size = M.fit_size(text, size, bw - 20)
    local w = M.font:width(text, size)
    M.text(r[1] + (bw - w) / 2, r[2] + (bh - size) / 2, text, size, c, alpha)
end

local LINE_H = 1.15   -- interligne (multiple de la taille)

-- Decoupe text en lignes de largeur <= max_w a la taille donnee ; nil si un
-- mot seul est trop large.
local function wrap(text, size, max_w)
    local lines, cur = {}, nil
    for word in tostring(text):gmatch("%S+") do
        if M.font:width(word, size) > max_w then return nil end
        local try = cur and (cur .. " " .. word) or word
        if cur and M.font:width(try, size) > max_w then
            lines[#lines + 1] = cur
            cur = word
        else
            cur = try
        end
    end
    if cur then lines[#lines + 1] = cur end
    return lines
end

-- Plus grande taille (de max_size a min_size) a laquelle le texte, coupe aux
-- espaces, tient dans max_w x max_h. Renvoie la taille et les lignes.
function M.fit_wrapped(text, max_size, min_size, max_w, max_h)
    for size = max_size, min_size, -2 do
        local lines = wrap(text, size, max_w)
        if lines and #lines * size * LINE_H <= max_h then
            return size, lines
        end
    end
    return min_size, wrap(text, min_size, max_w) or {tostring(text)}
end

-- Texte centre dans r, sur plusieurs lignes si besoin (taille gardee lisible).
function M.text_wrap_center(r, text, max_size, min_size, c, alpha)
    local bw, bh = r[3] - r[1], r[4] - r[2]
    local size, lines = M.fit_wrapped(text, max_size, min_size, bw - 20, bh - 10)
    local lh = size * LINE_H
    local y = r[2] + (bh - #lines * lh) / 2 + (lh - size) / 2
    for _, line in ipairs(lines) do
        local s = M.fit_size(line, size, bw - 20)
        local w = M.font:width(line, s)
        M.text(r[1] + (bw - w) / 2, y, line, s, c, alpha)
        y = y + lh
    end
end

-- Etiquette (fond + texte) ; ancre en haut a gauche (align "left") ou
-- en haut a droite (align "right") au point x, y. Renvoie le rectangle.
function M.tag(x, y, text, size, bg, fg, align, alpha)
    local pad = math.floor(size * 0.35)
    local w = M.font:width(text, size) + 2 * pad
    local h = size + 2 * pad
    local x1 = align == "right" and x - w or x
    local r = {x1, y, x1 + w, y + h}
    M.rect(r, bg, (alpha or 1) * 0.9)
    M.text(x1 + pad, y + pad, text, size, fg, alpha)
    return r
end

-- Fleche pleine (triangle) centree dans r, pointant vers dir ("left" ou
-- "right"), dessinee en bandes verticales : ne depend d'aucun glyphe.
function M.arrow(r, dir, c, alpha)
    local w, h = 56, 112
    local cx, cy = (r[1] + r[3]) / 2, (r[2] + r[4]) / 2
    local x0 = cx - w / 2
    local n = 28
    local sw = w / n
    for i = 0, n - 1 do
        local k = dir == "left" and (i + 1) / n or (n - i) / n
        local hh = h / 2 * k
        M.rect({x0 + i * sw, cy - hh, x0 + (i + 1) * sw, cy + hh}, c, alpha)
    end
end

function M.button(r, label, size, bg, fg)
    M.rect(r, bg)
    M.text_center(r, label, size, fg or M.C.white)
end

-- Image ajustee dans box sans deformation. Si elle n'est pas prete ou en
-- erreur : rectangle gris (au format ratio_w:ratio_h, 4:3 par defaut) + code.
-- Renvoie vrai si l'image a ete dessinee.
-- cover = true : l'image remplit toute la case (recadree au centre) au lieu
-- d'y tenir entiere avec des bandes vides.
function M.image(cache, file, box, alpha, code, ratio_w, ratio_h, cover)
    local img, w, h = cache.ready(file)
    if img and cover then
        img:draw(box[1], box[2], box[3], box[4], alpha or 1, layout.cover(w, h, box))
        return true
    end
    if img then
        local x1, y1, x2, y2 = layout.fit(w, h, box)
        img:draw(x1, y1, x2, y2, alpha or 1)
        return true
    end
    local x1, y1, x2, y2 = layout.fit(ratio_w or 4, ratio_h or 3, box)
    M.rect({x1, y1, x2, y2}, M.C.grey, alpha)
    if code and code ~= "" then
        M.text_center({x1, y1, x2, y2}, code, math.floor((y2 - y1) / 5),
                      M.C.white, alpha)
    end
    return false
end

return M
