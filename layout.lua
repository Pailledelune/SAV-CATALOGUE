-- Calculs de mise en page purs (ecran 1920x1080). Rectangles: {x1, y1, x2, y2}.
local M = {}

M.ZONES = {
    header = {0, 0, 1920, 70},
    content = {0, 70, 1920, 980},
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

-- Sommaire avec tuiles « speciales » (NOUVEAUTES, pages d'informations)
-- epinglees en bas au centre de la 4e rangee de la page 1. Les categories
-- ordinaires remplissent les rangees 1 a 3 depuis le haut (rangee incomplete
-- centree), puis les places libres de la 4e rangee, puis les pages suivantes.
local MAX_PINNED = SUMMARY_COLS

local function split_specials(regular, special)
    local reg, pinned = {}, {}
    for _, it in ipairs(regular) do reg[#reg + 1] = it end
    for i, it in ipairs(special) do
        if i <= MAX_PINNED then pinned[#pinned + 1] = it else reg[#reg + 1] = it end
    end
    return reg, pinned
end

function M.summary_pages(n_regular, n_special)
    if n_special <= 0 then return M.pages(n_regular, M.SUMMARY_PER_PAGE) end
    local k = math.min(n_special, MAX_PINNED)
    local reg = n_regular + (n_special - k)
    local first = M.SUMMARY_PER_PAGE - k
    return 1 + math.ceil(math.max(0, reg - first) / M.SUMMARY_PER_PAGE)
end

-- Liste de {item = ..., rect = {...}} pour la page demandee.
function M.summary_layout(regular, special, page, box, gap)
    gap = gap or DEFAULT_GAP
    local out = {}
    local reg, pinned = split_specials(regular, special)
    local k = #pinned
    if k == 0 or page > 1 then
        local skip = k == 0 and (page - 1) * M.SUMMARY_PER_PAGE
                     or (M.SUMMARY_PER_PAGE - k) + (page - 2) * M.SUMMARY_PER_PAGE
        local list = {}
        for i = skip + 1, math.min(skip + M.SUMMARY_PER_PAGE, #reg) do
            list[#list + 1] = reg[i]
        end
        for i, r in ipairs(M.summary_grid(#list, box, gap)) do
            out[#out + 1] = {item = list[i], rect = r}
        end
        return out
    end

    local bw, bh = box[3] - box[1], box[4] - box[2]
    local w = math.floor((bw - (SUMMARY_COLS - 1) * gap) / SUMMARY_COLS)
    local h = math.floor((bh - (SUMMARY_ROWS - 1) * gap) / SUMMARY_ROWS)
    local y0 = box[2] + math.floor((bh - (SUMMARY_ROWS * h + (SUMMARY_ROWS - 1) * gap)) / 2)
    local function row_y(row) return y0 + row * (h + gap) end
    local function col_x(col) return box[1] + col * (w + gap) end
    local function centered_x(n) return box[1] + math.floor((bw - (n * w + (n - 1) * gap)) / 2) end

    local top_slots = (SUMMARY_ROWS - 1) * SUMMARY_COLS
    local n_top = math.min(#reg, top_slots)
    for i = 0, n_top - 1 do
        local row = math.floor(i / SUMMARY_COLS)
        local in_row = math.min(SUMMARY_COLS, n_top - row * SUMMARY_COLS)
        local x = centered_x(in_row) + (i % SUMMARY_COLS) * (w + gap)
        out[#out + 1] = {item = reg[i + 1], rect = {x, row_y(row), x + w, row_y(row) + h}}
    end

    local last = SUMMARY_ROWS - 1
    local y = row_y(last)
    local n_side = math.min(#reg - n_top, SUMMARY_COLS - k)
    if n_side <= 0 then
        local x = centered_x(k)
        for i, it in ipairs(pinned) do
            local xi = x + (i - 1) * (w + gap)
            out[#out + 1] = {item = it, rect = {xi, y, xi + w, y + h}}
        end
        return out
    end
    -- 4e rangee partagee : speciales au centre, categories ordinaires autour
    local s0 = math.floor((SUMMARY_COLS - k) / 2)
    local free = {}
    for c = 0, SUMMARY_COLS - 1 do
        if c < s0 or c >= s0 + k then free[#free + 1] = c end
    end
    for j = 1, n_side do
        local x = col_x(free[j])
        out[#out + 1] = {item = reg[n_top + j], rect = {x, y, x + w, y + h}}
    end
    for i, it in ipairs(pinned) do
        local x = col_x(s0 + i - 1)
        out[#out + 1] = {item = it, rect = {x, y, x + w, y + h}}
    end
    return out
end

-- Intitule de la bande du bas d'une tuile du sommaire, ou nil s'il n'y a
-- rien a afficher (la bande disparait et le visuel occupe toute la tuile).
function M.tile_label(name, count, show_name, show_count)
    local parts = {}
    if show_name and name and name ~= "" then parts[#parts + 1] = name end
    if show_count then parts[#parts + 1] = "(" .. (count or 0) .. ")" end
    if #parts == 0 then return nil end
    return table.concat(parts, " ")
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
