local M = {}
M.__index = M

function M.new(opts)
    opts = opts or {}
    return setmetatable({
        threshold = opts.threshold or 40,
        pressed = false,
    }, M)
end

function M:update(down, x, y)
    if down then
        if not self.pressed then
            self.pressed = true
            self.x0, self.y0 = x, y
            self.maxd, self.maxdx, self.maxdy, self.exc = 0, 0, 0, 0
            return nil
        end
        local dx, dy = x - self.x0, y - self.y0
        local d = math.sqrt(dx * dx + dy * dy)
        if d > self.maxd then self.maxd = d end
        if math.abs(dx) > self.maxdx then
            self.maxdx = math.abs(dx)
            self.exc = dx
        end
        if math.abs(dy) > self.maxdy then self.maxdy = math.abs(dy) end
        return nil
    end
    if not self.pressed then return nil end
    self:update(true, x, y) -- take the release point into account
    self.pressed = false
    if self.maxd < self.threshold then
        return {type = "tap", x = self.x0, y = self.y0}
    end
    if self.maxdx >= self.threshold and self.maxdx > self.maxdy then
        return {type = "swipe", dir = self.exc < 0 and "left" or "right"}
    end
    return nil
end

return M
