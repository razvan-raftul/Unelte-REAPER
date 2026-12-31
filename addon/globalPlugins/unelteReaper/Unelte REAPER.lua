-- Unelte REAPER: partea din REAPER a addonului NVDA „Unelte REAPER”.
-- Pornește odată cu REAPER, dar tace: toate funcțiile sunt oprite până le pornești tu cu scurtătura lor
-- (scurtăturile le prinde addonul NVDA). La următoarea deschidere a REAPER sunt din nou oprite.
--   distors: bip și „Distors pe master, scade volumul cu 2 dB”, plus „Poți urca pista 1 cu 4 dB”
--   timp:    la derulare spune locul, „3 minute și 30 de secunde”
--   info:    comandă; spune unde ești și cât durează piesa (merge oricând)
-- O funcție nouă: încă un tabel în FUNCTII, cu nume, pornit, reset() și pas(acum).

-- ===== SETĂRI distors =====
local TOLERANTA = 0.5      -- dB; vârfurile mai mici de atât peste 0 dB (piese masterizate, MP3) nu dau alarmă
local PAUZA = 5            -- secunde între două anunțuri de distors, ca vorbirea să nu rămână în urmă
local PAUZA_REGLAJ = 1.5   -- după ce schimbi volumul: cât ascultă înainte să spună dacă tot distorsionează
local CATE_PISTE = 3       -- la distors spune cel mult atâtea piste, cele mai tari
local ANUNTA_INCET = true  -- spune și „poți urca”
local FEREASTRA = 5        -- la câte secunde de redare spune cât poți urca
local DE_CATE_ORI = 3      -- de câte ori, cel mult, la o pornire a redării
-- ===== SETĂRI timp =====
local LINISTE = 0.4        -- secunde fără altă săritură până spune locul (OSARA vorbește întâi)
local SARITURA = 0.3       -- secunde: cât trebuie să sară cursorul la redare ca să fie derulare
-- ==========================

local TEMP = os.getenv("TEMP") or "C:\\Windows\\Temp"
local SEP = package.config:sub(1, 1)
local FIS_MESAJE = TEMP .. SEP .. "reaper_unelte.txt"
local FIS_COMENZI = TEMP .. SEP .. "reaper_unelte_comenzi.txt"

-- ---------- vorbirea cu addonul NVDA ----------
-- Ambele fișiere țin ultimele câteva rânduri, fiecare cu un număr care crește: „număr tip text”.
-- Așa nu se pierde niciun mesaj când vin două deodată.
local function citeste_randuri(cale)
  local f = io.open(cale, "r")
  if not f then return {} end
  local t = f:read("a") or ""
  f:close()
  local r = {}
  for nr, rest in t:gmatch("(%d+) ([^\r\n]*)\r?\n") do r[#r + 1] = {math.tointeger(tonumber(nr)), rest} end
  return r
end

local function ultimul_numar(cale)
  local m = 0
  for _, x in ipairs(citeste_randuri(cale)) do if x[1] and x[1] > m then m = x[1] end end
  return m
end

local numar = math.max(os.time() * 1000, ultimul_numar(FIS_MESAJE))
local mesaje, de_scris = {}, false

local function scrie_fisierul()
  local f = io.open(FIS_MESAJE, "w")
  if not f then return end             -- ocupat: mai încearcă la pasul următor
  f:write(table.concat(mesaje, "\n") .. "\n")
  f:close()
  de_scris = false
end

local function spune(tip, text)
  numar = numar + 1
  mesaje[#mesaje + 1] = string.format("%d %s %s", numar, tip, (text:gsub("[\r\n]+", " ")))
  if #mesaje > 10 then table.remove(mesaje, 1) end
  de_scris = true
end

-- ---------- distors ----------
local distors = {nume = "Detectorul de distors", pornit = false}
local D

function distors.reset()
  D = {peste = {}, tare = {}, tinut = {}, urmatorul = 0, ignora = 0}
end

-- cel mai tare vârf nou al pistei, în dB
local function varf(pista, canale, cheie)
  local maxim = -1000
  for c = 0, canale - 1 do
    local a = reaper.Track_GetPeakInfo(pista, c)
    if a and a > 0 then maxim = math.max(maxim, 20 * math.log(a, 10)) end
    -- vârful ținut minte de REAPER, fără să-l ștergem: când crește, a fost un vârf nou, poate între două
    -- citiri de-ale noastre
    local h = reaper.Track_GetPeakHoldDB(pista, c, false)
    if h then
      local k = cheie .. "/" .. c
      local vechi = D.tinut[k]
      if vechi and h > vechi + 0.00001 and h > -1.49 then maxim = math.max(maxim, h * 100) end
      D.tinut[k] = h
    end
  end
  return maxim
end

local function noteaza(t, k, v)
  if not t[k] or v > t[k] then t[k] = v end
end

function distors.pas(acum)
  local stare = reaper.GetPlayState()
  local reda, inregistreaza = stare & 5 ~= 0, stare & 4 ~= 0
  if reda and not D.reda then
    D.tare, D.anunturi, D.urca_la = {}, 0, acum + FEREASTRA
  end
  D.reda = reda

  local master = reaper.GetMasterTrack(0)
  local piste, semn = {}, {}
  local function reglaj(p)
    semn[#semn + 1] = string.format("%s:%.5f:%d", tostring(p), reaper.GetMediaTrackInfo_Value(p, "D_VOL"),
      math.floor(reaper.GetMediaTrackInfo_Value(p, "B_MUTE") + 2 * reaper.GetMediaTrackInfo_Value(p, "I_SOLO")))
  end
  reglaj(master)
  local citite = {{cheie = "master", v = varf(master, 2, "master")}}
  for i = 0, reaper.CountTracks(0) - 1 do
    local p = reaper.GetTrack(0, i)
    local k = tostring(p)
    reglaj(p)
    -- o pistă armată arată pe contor intrarea (microfonul); o măsurăm doar când înregistrezi
    if inregistreaza or reaper.GetMediaTrackInfo_Value(p, "I_RECARM") ~= 1 then
      local _, n = reaper.GetSetMediaTrackInfo_String(p, "P_NAME", "", false)
      if not n or n == "" then n = tostring(i + 1) end
      local canale = math.max(2, math.floor(reaper.GetMediaTrackInfo_Value(p, "I_NCHAN")))
      piste[#piste + 1] = {cheie = k, nume = "pista " .. n}
      citite[#citite + 1] = {cheie = k, v = varf(p, canale, k)}
    end
  end

  -- ai schimbat un volum (sau mut, solo): ce s-a măsurat înainte nu mai e valabil
  local s = table.concat(semn, "|")
  if D.semn and s ~= D.semn then
    D.peste, D.tare = {}, {}
    D.ignora = acum + 0.3
    D.urmatorul = acum + PAUZA_REGLAJ
    D.urca_la = acum + FEREASTRA
  end
  D.semn = s
  if acum < D.ignora then return end

  for _, x in ipairs(citite) do
    if x.v > TOLERANTA then noteaza(D.peste, x.cheie, x.v) end
    if reda then noteaza(D.tare, x.cheie, x.v) end
  end

  -- distorsul se aude doar când trece masterul de 0 dB
  if not D.peste.master then
    D.peste = {}
  elseif acum >= D.urmatorul then
    local text = "Distors pe master, scade volumul cu " .. math.ceil(D.peste.master) .. " dB"
    local tari = {}
    for _, p in ipairs(piste) do
      if D.peste[p.cheie] then tari[#tari + 1] = {p.nume, D.peste[p.cheie]} end
    end
    table.sort(tari, function(a, b) return a[2] > b[2] end)
    for i = 1, math.min(CATE_PISTE, #tari) do
      text = text .. ". Pe " .. tari[i][1] .. " cu " .. math.ceil(tari[i][2]) .. " dB"
    end
    spune("distors", text)
    D.peste = {}
    D.urmatorul = acum + PAUZA
  end

  if not (reda and ANUNTA_INCET) or D.anunturi >= DE_CATE_ORI or acum < D.urca_la then return end
  D.urca_la = acum + FEREASTRA
  local vm = D.tare.master
  if not vm or vm <= -60 then return end
  local loc = math.floor(-vm)
  if loc < 1 then return end
  local urca = {}
  for _, p in ipairs(piste) do
    local v = D.tare[p.cheie]
    if v and v > -60 then                     -- sub -60 dB pe pistă nu se cântă nimic
      local cat = math.min(math.floor(-v), loc)
      if cat >= 1 then urca[#urca + 1] = p.nume .. " cu " .. cat .. " dB" end
    end
  end
  if #urca == 0 then urca[1] = "masterul cu " .. loc .. " dB" end
  D.anunturi = D.anunturi + 1
  spune("urca", "Poți urca " .. table.concat(urca, ". Poți urca "))
end

-- ---------- timp ----------
local timp = {nume = "Timpul la derulare", pornit = false}
local T

function timp.reset() T = {} end

local function cu_unitate(n, unu, multi)
  if n == 1 then return "1 " .. unu end
  local r = n % 100
  if n == 0 or (r >= 1 and r <= 19) then return n .. " " .. multi end
  return n .. " de " .. multi
end

local function in_cuvinte(secunde)
  local t = math.max(0, math.floor(secunde + 0.0001))
  local h, m, s = t // 3600, (t % 3600) // 60, t % 60
  local parti = {}
  if h > 0 then parti[#parti + 1] = cu_unitate(h, "oră", "ore") end
  if m > 0 then parti[#parti + 1] = cu_unitate(m, "minut", "minute") end
  if s > 0 or #parti == 0 then parti[#parti + 1] = cu_unitate(s, "secundă", "secunde") end
  if #parti == 1 then return parti[1] end
  return table.concat(parti, ", ", 1, #parti - 1) .. " și " .. parti[#parti]
end

local function pozitie()
  local stare = reaper.GetPlayState()
  if stare & 5 ~= 0 then return reaper.GetPlayPosition(), stare end
  return reaper.GetCursorPosition(), stare
end

function timp.pas(acum)
  local poz, stare = pozitie()
  if T.poz and stare == T.stare then
    local reda = stare & 1 == 1
    local asteptat = T.poz
    if reda and stare & 2 == 0 then asteptat = asteptat + (acum - T.acum) * reaper.Master_GetPlayRate(0) end
    if math.abs(poz - asteptat) > (reda and SARITURA or 0.0005) then T.la = acum + LINISTE end
  end
  -- la pornirea sau oprirea redării locul se schimbă singur: nu se spune
  T.poz, T.acum, T.stare = poz, acum, stare
  if T.la and acum >= T.la then
    T.la = nil
    spune("timp", in_cuvinte(poz))
  end
end

-- ---------- comenzi și bucla ----------
local FUNCTII = {distors = distors, timp = timp}

local function comuta(f)
  f.pornit = not f.pornit
  f.reset()
  spune("stare", f.nume .. (f.pornit and " pornit" or " oprit"))
end

local ultima_comanda = ultimul_numar(FIS_COMENZI)     -- ce era dinainte nu contează
local ultima_verificare = 0

local function comenzi()
  for _, x in ipairs(citeste_randuri(FIS_COMENZI)) do
    if x[1] and x[1] > ultima_comanda then
      ultima_comanda = x[1]
      if FUNCTII[x[2]] then
        comuta(FUNCTII[x[2]])
      elseif x[2] == "info" then
        spune("stare", "Ești la " .. in_cuvinte((pozitie())) .. " din " .. in_cuvinte(reaper.GetProjectLength(0)))
      end
    end
  end
end

local function bucla()
  local acum = reaper.time_precise()
  if acum - ultima_verificare >= 0.1 then
    ultima_verificare = acum
    comenzi()
  end
  for _, f in pairs(FUNCTII) do
    if f.pornit then
      local ok, eroare = pcall(f.pas, acum)
      if not ok then                      -- se oprește doar funcția cu probleme, restul merge
        f.pornit = false
        spune("stare", f.nume .. " s-a oprit din cauza unei erori: " .. tostring(eroare))
      end
    end
  end
  if de_scris then scrie_fisierul() end
  reaper.defer(bucla)
end

-- pornit a doua oară, scriptul se reîncarcă fără întrebări (REAPER 7)
if reaper.set_action_options then reaper.set_action_options(1 | 2) end
bucla()
