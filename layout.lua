-- Calculs de mise en page purs (ecran 1920x1080). Rectangles: {x1, y1, x2, y2}.
local M = {}

M.ZONES = {
    header = {0, 0, 1920, 100},
    content = {0, 100, 1920, 980},
    banner = {0, 980, 1920, 1080},
    idle = {0, 0, 1920, 980},
}

local DEFAULT_GAP = 20
local SUMMARY_COLS = 6
local SUMMARY_ROWS = 4
M.SUMMARY_PER_PAGE = SUMMARY_COLS * SUMMARY_ROWS

-- Rectangle de ratio img_w:img_h le plus grand possible, centre dans box.
function M.fit(img_w, img_h, box)
    local bw, bh = box[3] - box[1], box[4] - box[2]
    local w, h
    if bw * img_h <= bh * img_w then
        w, h = bw, bw * img_h / img_w
    else
        w, h = bh * img_w / img_h, bh
    end
    local x1 = box[1] + (bw - w) / 2
    local y1 = box[2] + (bh - h) / 2
    return x1, y1, x1 + w, y1 + h
end

-- Coordonnees de texture (0..1) pour que l'image remplisse box sans
-- deformation : la partie qui depasse est recadree, au centre.
function M.cover(img_w, img_h, box)
    local bw, bh = box[3] - box[1], box[4] - box[2]
    if bw * img_h > bh * img_w then
        -- case plus large que l'image : on coupe en haut et en bas
        local keep = (img_w * bh / bw) / img_h
        return 0, (1 - keep) / 2, 1, (1 + keep) / 2
    elseif bw * img_h < bh * img_w then
        local keep = (img_h * bw / bh) / img_w
        return (1 - keep) / 2, 0, (1 + keep) / 2, 1
    end
    return 0, 0, 1, 1
end

-- cols x rows cellules 4:3 maximales, centrees dans box, ligne par ligne.
function M.grid(cols, rows, box, gap)
    gap = gap or DEFAULT_GAP
    local bw, bh = box[3] - box[1], box[4] - box[2]
    local w = math.min((bw - (cols - 1) * gap) / cols,
                       (bh - (rows - 1) * gap) * 4 / 3 / rows)
    local h = w * 3 / 4
    local x0 = box[1] + (bw - (cols * w + (cols - 1) * gap)) / 2
    local y0 = box[2] + (bh - (rows * h + (rows - 1) * gap)) / 2
    local cells = {}
    for r = 0, rows - 1 do
        for c = 0, cols - 1 do
            local x1 = x0 + c * (w + gap)
            local y1 = y0 + r * (h + gap)
            cells[#cells + 1] = {x1, y1, x1 + w, y1 + h}
        end
    end
    return cells
end

function M.pages(n_items, per_page)
    return math.max(1, math.ceil(n_items / per_page))
end

function M.page_slice(items, per_page, page)
    local out = {}
    if page < 1 then return out end
    local first = (page - 1) * per_page + 1
    for i = first, math.min(first + per_page - 1, #items) do
        out[#out + 1] = items[i]
    end
    return out
end

-- Tuiles d'UNE page : grille fixe 6 x 4 (24 max). La taille d'une tuile ne
-- depend pas du nombre de categories (un seul gabarit d'image) ; les
-- rangees utilisees sont centrees verticalement, la derniere horizontalement.
function M.summary_grid(n_tiles, box, gap)
    gap = gap or DEFAULT_GAP
    local n = math.min(n_tiles, M.SUMMARY_PER_PAGE)
    local rects = {}
    if n <= 0 then return rects end
    local bw, bh = box[3] - box[1], box[4] - box[2]
    local w = math.floor((bw - (SUMMARY_COLS - 1) * gap) / SUMMARY_COLS)
    local h = math.floor((bh - (SUMMARY_ROWS - 1) * gap) / SUMMARY_ROWS)
    local rows = math.ceil(n / SUMMARY_COLS)
    local y0 = box[2] + math.floor((bh - (rows * h + (rows - 1) * gap)) / 2)
    for i = 0, n - 1 do
        local row = math.floor(i / SUMMARY_COLS)
        local in_row = math.min(SUMMARY_COLS, n - row * SUMMARY_COLS)
        local x0 = box[1] + math.floor((bw - (in_row * w + (in_row - 1) * gap)) / 2)
        local x1 = x0 + (i % SUMMARY_COLS) * (w + gap)
        local y1 = y0 + row * (h + gap)
        rects[#rects + 1] = {x1, y1, x1 + w, y1 + h}
    end
    return rects
end

-- Derniere region ajoutee gagne ; x1/y1 inclus, x2/y2 exclus.
function M.hit(regions, x, y)
    for i = #regions, 1, -1 do
        local r = regions[i].rect
        if x >= r[1] and x < r[3] and y >= r[2] and y < r[4] then
            return regions[i].id
        end
    end
    return nil
end

return M
