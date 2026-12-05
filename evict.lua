-- Politique d'eviction du cache d'images (module pur, sans API info-beamer).
-- used : {cle -> numero de la derniere trame d'utilisation}.
-- Renvoie les cles a liberer : toute entree inutilisee depuis plus de max_age
-- trames, puis, si le cache depasse encore max_cached, les plus anciennes
-- entrees non utilisees pendant la trame courante.
local M = {}

function M.select(used, frame, max_cached, max_age)
    local out, rest, count = {}, {}, 0
    for key, f in pairs(used) do
        if frame - f > max_age then
            out[#out + 1] = key
        else
            count = count + 1
            if f < frame then rest[#rest + 1] = key end
        end
    end
    table.sort(rest, function(a, b)
        if used[a] ~= used[b] then return used[a] < used[b] end
        return tostring(a) < tostring(b)
    end)
    for _, key in ipairs(rest) do
        if count <= max_cached then break end
        out[#out + 1] = key
        count = count - 1
    end
    return out
end

return M
