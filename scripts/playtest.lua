-- Headless playtest driver for MAME: boots the disk, starts the game from
-- DynoSprite's menu, and then flies the bee with a simple autopilot -- to the
-- nearest bloom while it has room, home to the hive when it is full, and away
-- from any wasp that gets close.  It prints the game's own globals every
-- half second and saves a screenshot every few seconds.
--
--     scripts/playtest.sh [seconds]

local BOOT       = 240
local START      = 1200
local TAP_ON, TAP_PERIOD = 20, 90
local SNAP_EVERY = 180
local TRACE      = 30

local GLOBALS    = 0x2620
local MAGIC0, MAGIC1 = 0x4e, 0x52
-- Offsets into GameGlobals (game/objects/object_info.h).  Keep in step.
local G_STATE, G_LIVES, G_SCORE, G_HIGH = 3, 4, 5, 8
local G_DAY, G_LOAD, G_DELIV, G_INVULN = 11, 12, 13, 15
local G_BEEX, G_BEEY = 19, 21
local G_TICK = 17
local ticks, tick_from = 0, nil

local COT_PTR    = 0x2089  -- Obj_CurrentTablePtr
local NUM_PTR    = 0x2088  -- Obj_NumCurrent
local COB_SIZE   = 16
local WASP_G, FLOWER_G = 2, 3
local HIVE_X, HIVE_Y = 74, 96

local frames, play_from = 0, nil
local changed_at = nil
local nsnaps = 0
local function snap() manager.machine.video:snapshot(); nsnaps = nsnaps + 1 end
local stats = { sips = 0, deliveries = 0, stings = 0, overs = 0, maxday = 1 }
local last = {}

local function field(name)
  for _, port in pairs(manager.machine.ioport.ports) do
    local f = port.fields[name]
    if f then return f end
  end
end
local KEYS = {}
local function hold(name, on)
  KEYS[name] = KEYS[name] or field(name)
  KEYS[name]:set_value(on and 1 or 0)
end

local function objects(mem)
  local cot = mem:read_u16(COT_PTR)
  local n = mem:read_u8(NUM_PTR)
  local list = {}
  for i = 0, n - 1 do
    local cob = cot + i * COB_SIZE
    list[#list + 1] = {
      group = mem:read_u8(cob), active = mem:read_u8(cob + 2),
      x = mem:read_u16(cob + 4), y = mem:read_u16(cob + 6),
      st = mem:read_u16(cob + 8),
    }
  end
  return list
end

local function steer(mem)
  local g = GLOBALS
  local bx, by = mem:read_u16(g + G_BEEX), mem:read_u16(g + G_BEEY)
  local load = mem:read_u8(g + G_LOAD)
  local tx, ty = HIVE_X, HIVE_Y
  local objs = objects(mem)
  if load < 3 then
    local best
    for _, o in ipairs(objs) do
      if o.group == FLOWER_G and mem:read_u8(o.st + 1) == 1 then
        local d = math.abs(o.x + 6 - bx) + math.abs(o.y + 6 - by)
        if not best or d < best then best, tx, ty = d, o.x + 6, o.y + 6 end
      end
    end
    if not best and load > 0 then tx, ty = HIVE_X, HIVE_Y
    elseif not best then tx, ty = 130, 110 end
  end
  -- Dodge: a wasp inside 28 pixels pushes the target directly away from it.
  for _, o in ipairs(objs) do
    if o.group == WASP_G and o.active == 3 then
      local dx, dy = bx - o.x, by - o.y
      if math.abs(dx) + math.abs(dy) < 28 then
        tx, ty = bx + dx * 4, by + dy * 4
      end
    end
  end
  hold("LEFT", tx < bx - 2)
  hold("RIGHT", tx > bx + 2)
  hold("UP", ty < by - 2)
  hold("DOWN", ty > by + 2)
end

local function tick()
  frames = frames + 1
  if frames == BOOT then
    manager.machine.natkeyboard:post('LOADM"NECTAR":EXEC\n')
    return
  end
  local mem = manager.machine.devices[":maincpu"].spaces["program"]
  if play_from == nil then
    if frames % 300 == 0 then snap() end
    if frames < START then return end
    if mem:read_u8(GLOBALS + 1) == MAGIC0 and mem:read_u8(GLOBALS + 2) == MAGIC1 then
      play_from = frames
      hold("SPACE", false)
      print(string.format("game running at frame %d", frames))
    else
      hold("SPACE", (frames - START) % TAP_PERIOD < TAP_ON)
    end
    return
  end

  local g = GLOBALS
  local t = mem:read_u8(g + G_TICK)
  -- Time the game from its first tick, not from when the bee stamped its
  -- magic: that happens during level loading, and counting the load would
  -- make a healthy game look slow for the first minute.
  if last.tick and t ~= last.tick then
    if tick_from == nil then tick_from = frames
    else ticks = ticks + ((t - last.tick) % 256) end
  end
  local state = mem:read_u8(g + G_STATE)
  local load = mem:read_u8(g + G_LOAD)
  local lives = mem:read_u8(g + G_LIVES)
  local day = mem:read_u8(g + G_DAY)
  if last.load and load > last.load then stats.sips = stats.sips + (load - last.load) end
  if last.load and load == 0 and last.load > 0 and state ~= 2 and last.state ~= 2 then
    stats.deliveries = stats.deliveries + 1
  end
  if last.state and state == 2 and last.state ~= 2 then stats.stings = stats.stings + 1 end
  if last.state and state == 4 and last.state ~= 4 then
    stats.overs = stats.overs + 1
    print(string.format("GAME OVER at frame %d, score %02x%02x%02x day %d",
      frames, mem:read_u8(g + G_SCORE), mem:read_u8(g + G_SCORE + 1),
      mem:read_u8(g + G_SCORE + 2), day))
  end
  if day > stats.maxday then stats.maxday = day end
  last.load, last.tick = load, t

  -- Pictures of every state change, a beat after it happens, so the banners
  -- and the stung bee are caught on camera.
  if last.state ~= nil and state ~= last.state then changed_at = frames end
  last.state = state
  if changed_at and (frames - changed_at == 12 or frames - changed_at == 150 or frames - changed_at == 182) then
    print(string.format("snapshot %04d: state %d +%d", nsnaps, state, frames - changed_at))
    snap()
  end
  if state == 4 then
    for _, k in ipairs({"LEFT", "RIGHT", "UP", "DOWN"}) do hold(k, false) end
    -- Wait a few seconds before restarting, so PRESS FIRE gets its turn.
    hold("SPACE", changed_at and frames - changed_at > 240 and (frames % 40) < 10)
  else
    hold("SPACE", false)
    steer(mem)
  end

  if (frames - play_from) % SNAP_EVERY == 0 then snap() end
  if TRACE and (frames - play_from) % TRACE == 0 then
    print(string.format(
      "f=%d state=%d lives=%d score=%02x%02x%02x hi=%02x%02x%02x day=%d load=%d deliv=%d inv=%d bee=%d,%d | sips=%d deliveries=%d stings=%d overs=%d",
      frames, state, lives, mem:read_u8(g + G_SCORE), mem:read_u8(g + G_SCORE + 1),
      mem:read_u8(g + G_SCORE + 2), mem:read_u8(g + G_HIGH), mem:read_u8(g + G_HIGH + 1),
      mem:read_u8(g + G_HIGH + 2), day, load, mem:read_u8(g + G_DELIV),
      mem:read_u8(g + G_INVULN), mem:read_u16(g + G_BEEX), mem:read_u16(g + G_BEEY),
      stats.sips, stats.deliveries, stats.stings, stats.overs))
    print(string.format("  game ticks per second: %.1f", ticks * 60 / math.max(1, frames - (tick_from or frames))))
  end
end

if emu.add_machine_frame_notifier then
  frame_notifier = emu.add_machine_frame_notifier(tick)
else
  emu.register_frame_done(tick)
end
