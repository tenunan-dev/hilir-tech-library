# ROT technology options

11 technologies, from commercial to lab stage. Generated from catalog/technologies/; every figure links to its source.

| Technology | Category | Maturity | TRL | Suppliers | Cost figures |
| --- | --- | --- | --- | --- | --- |
| [Air coolers and cooling towers](#rot-air-coolers-cooling-towers) | Static equipment | commercial |  | Alfa Laval (finned tube air heat exchangers); Hamon (cooling tower design (named in the Wikipedia reference)); SPX Cooling Technologies |  |
| [Centrifugal and axial compressors](#rot-centrifugal-axial-compressors) | Rotating equipment | commercial |  | Siemens Energy (axial and centrifugal process compressors for oil and gas to API 617); Mitsubishi Heavy Industries (MCO-I) (API 617 centrifugal compressors with dedicated performance test stand); Elliott Group (centrifugal and axial compressors for refinery and gas service); Baker Hughes (centrifugal and integrally-geared compressors for LNG and gas processing); Atlas Copco (process centrifugal compressors to API 617, up to 205 bar(a)) |  |
| [Centrifugal and positive displacement pumps](#rot-pumps) | Rotating equipment | commercial |  | American Marsh (early self-priming centrifugal pump (1938)); Sulzer (API 610 centrifugal process pumps (overhung, between-bearing, vertical)); Flowserve (API 610 process pumps for refinery and petrochemical service); KSB (API 610 centrifugal pumps); ITT Goulds Pumps (API 610 pump families (BB1/BB2/BB3/OH2), more than 20,000 API pumps installed) |  |
| [Columns, trays and structured packing](#rot-columns-trays-packing) | Static equipment | commercial |  | Koch-Glitsch (trays and structured/random packing for separation columns); Sulzer (column internals: structured packing, trays and column technology) |  |
| [Fired heaters and low-NOx burners](#rot-fired-heaters-low-nox-burners) | Static equipment | commercial |  | ClearSign (Duplex ceramic-tile flame retrofit); Hamworthy Peabody Combustion (ECOjet staged-gas boiler burner (not a heater burner)) |  |
| [Mechanical seals, magnetic bearings and integrated motor-compressors](#rot-seals-bearings-motor-compressors) | Rotating equipment | commercial |  | Gallagher Seals; Omniseal Solutions; Ashton Seals |  |
| [Pressure vessels, reactors and cryogenic tanks](#rot-pressure-vessels-reactors-tanks) | Static equipment | commercial |  |  |  |
| [Reciprocating and screw compressors](#rot-reciprocating-screw-compressors) | Rotating equipment | commercial |  |  |  |
| [Shell-and-tube, plate and printed-circuit heat exchangers](#rot-heat-exchangers) | Static equipment | commercial |  | Alfa Laval (plate-and-frame and welded plate heat exchangers); Heatric (Parker Hannifin) (printed-circuit heat exchangers (diffusion-bonded), design pressure above 900 bar class up to about 1,000 bar, temperatures 76 K to 1,255 K) |  |
| [Steam turbines and expanders](#rot-steam-turbines-expanders) | Rotating equipment | commercial |  | Siemens Energy; GE Vernova; Mitsubishi Heavy Industries; Baker Hughes; MAN Energy Solutions; Doosan Skoda Power; Dongfang Electric; Shanghai Electric | maintenance cost: 0.005 USD per kWh |
| [Valves and actuators](#rot-valves-actuators) | Static equipment | commercial |  | Emerson (Fisher control valves and digital valve controllers); Velan (gate, globe, check and cryogenic valves for refining and gas); Flowserve (automated valves and actuators (Valtek, Worcester)) |  |

## Air coolers and cooling towers
<a id="rot-air-coolers-cooling-towers"></a>

Air coolers pass hot process fluid through finned tubes cooled by fan-driven air; cooling towers reject heat by evaporating water. Both remove process heat when cooling water or low ambient air is the sink.

```mermaid
flowchart LR
    HOT["Hot process fluid enters finned tube bundle or tower fill<br/><small>header box, fill</small>"]
    AIR["Fans move air across tubes or tower fill<br/><small>fans</small>"]
    REJ["Heat rejected to air; evaporation in a tower<br/><small>drift eliminators</small>"]
    COOL["Cooled fluid returns to the process<br/><small>basin</small>"]
    HOT --> AIR
    AIR --> REJ
    REJ --> COOL
```

**Key equipment:** finned tube bundles, fans, fill, drift eliminators, basin.

**Performance:**
- API 661 air cooler temperature limit: up to 400 degC (up to); Alfa Laval states API 661 units handle up to 400 degC. [source](https://www.alfalaval.com/products/heat-transfer/finned-tube-air-heat-exchangers/Finned-tube-air-heat-exchangers/)
- API 661 air cooler pressure limit: up to 700 bar (up to); Alfa Laval states API 661 units handle up to 700 bar. [source](https://www.alfalaval.com/products/heat-transfer/finned-tube-air-heat-exchangers/Finned-tube-air-heat-exchangers/)
- refinery cooling water circulation: 80000 m3/h; example of a 300,000 bbl/d refinery given in the Wikipedia cooling tower article. [source](https://en.wikipedia.org/wiki/Cooling_tower)
- cooling tower make-up water: 5 % of circulation (perhaps); stated for a 700 MWth coal plant example. [source](https://en.wikipedia.org/wiki/Cooling_tower)

**Missing inputs:**
- air cooler and tower capex and opex (costs): No cost figures in the pages read. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open). Next: Add cost per duty with year.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28; ubiquitous equipment. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. no open TRL table found (IEA ETP guide checked 2026-10-28). Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://www.alfalaval.com/products/heat-transfer/finned-tube-air-heat-exchangers/Finned-tube-air-heat-exchangers/), [2](https://en.wikipedia.org/wiki/Cooling_tower). Last reviewed 2026-10-28.

## Centrifugal and axial compressors
<a id="rot-centrifugal-axial-compressors"></a>

A spinning impeller adds energy to a continuous gas flow; a diffuser turns the kinetic energy into static pressure. In oil and gas they drive pipelines, refining, gas processing and reinjection.

```mermaid
flowchart LR
    INLET["Gas enters through inlet and guide vanes<br/><small>inlet</small>"]
    IMP["Impeller adds energy to the flow<br/><small>impeller, driver</small>"]
    DIFF["Diffuser converts velocity to pressure<br/><small>diffuser</small>"]
    COLL["Collector or volute delivers gas downstream<br/><small>volute</small>"]
    INLET --> IMP
    IMP --> DIFF
    DIFF --> COLL
```

**Key equipment:** impeller, diffuser, casing, gas turbine or electric driver, dry gas seals, anti-surge control.

**Performance:**
- oilfield reinjection discharge pressure: 700 bar (approaching); barrel-style casings for gas reinjection, as stated. [source](https://en.wikipedia.org/wiki/Centrifugal_compressor)
- single-stage pressure ratio: 1-10 ratio (few exceed 10:1); single-stage machines; the 8 stated is a helicopter engine example, not process duty. [source](https://en.wikipedia.org/wiki/Centrifugal_compressor)
- polytropic efficiency, process centrifugal compressors: 70-85 %; Typical 70-85% polytropic efficiency, approaching 90% for the best machines.. [source](https://oaktrust.library.tamu.edu/bitstreams/c92a37d9-5159-4a42-9b12-0b349c306028/download)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28; OEM quotes only. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28; ubiquitous equipment. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. no open TRL table found (IEA ETP guide checked 2026-10-28). Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Centrifugal_compressor). Last reviewed 2026-11-17.

## Centrifugal and positive displacement pumps
<a id="rot-pumps"></a>

A centrifugal pump converts rotational kinetic energy into hydrodynamic energy of the fluid with an impeller inside a volute or diffuser casing. Positive-displacement pumps suit high pressure and are the alternative.

```mermaid
flowchart LR
    EYE["Fluid enters at the eye of the casing<br/><small>suction</small>"]
    IMP["Impeller accelerates the fluid outward<br/><small>impeller, driver</small>"]
    VOL["Volute or diffuser slows it and raises pressure<br/><small>volute</small>"]
    EYE --> IMP
    IMP --> VOL
```

**Key equipment:** impeller, casing, shaft and bearings, seal or gland, driver (motor or turbine).

**Performance:**
- boiler feed pump flow: 150 L/s per pump at 21 MPa; two pumps in parallel for a 350 MW unit, example given in the article. [source](https://en.wikipedia.org/wiki/Centrifugal_pump)
- best-efficiency-point efficiency: 80-91 %; 80% for a 36 m3/h pump at ns 30 and about 87% at 180 m3/h; 91% or more for large pumps at optimum specific speed.. [source](https://www.pumpsandsystems.com/article/what-really-determines-centrifugal-pump-efficiency)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28; vendor quotes only. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28; ubiquitous equipment. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. no open TRL table found (IEA ETP guide checked 2026-10-28). Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Centrifugal_pump), [2](https://en.wikipedia.org/wiki/Pump). Last reviewed 2026-11-17.

## Columns, trays and structured packing
<a id="rot-columns-trays-packing"></a>

A fractionating column separates liquids by volatility; vapour and liquid contact on trays or packing. Packing gives low pressure drop, which suits vacuum service.

```mermaid
flowchart LR
    FEED["Feed enters the column<br/><small>feed nozzle</small>"]
    CONTACT["Vapour rises and liquid descends over trays or packing<br/><small>trays, packing</small>"]
    TOP["Overhead condensed; part returned as reflux<br/><small>condenser</small>"]
    BOT["Bottoms reboiled<br/><small>reboiler</small>"]
    FEED --> CONTACT
    CONTACT --> TOP
    TOP --> BOT
```

**Key equipment:** trays, random and structured packing, reboiler, condenser, reflux drum.

**Performance:**
- industrial column diameter: 0.65-6 m; range stated for industrial columns. [source](https://en.wikipedia.org/wiki/Fractionating_column)
- industrial column height: 6-60 m (or more); range stated. [source](https://en.wikipedia.org/wiki/Fractionating_column)
- share of plant energy use: 40 % (about); stated for a typical chemical plant. [source](https://en.wikipedia.org/wiki/Fractionating_column)
- HETP, structured versus random packing: 0.15-0.6 m; 150 mm for high-performance structured packing in low-pressure distillation, up to 600 mm or more for random packing in difficult services.. [source](https://c-psystems.com/glossary-hetp)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28; vendor quotes only. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28; ubiquitous equipment. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. no open TRL table found (IEA ETP guide checked 2026-10-28). Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Fractionating_column). Last reviewed 2026-11-17.

## Fired heaters and low-NOx burners
<a id="rot-fired-heaters-low-nox-burners"></a>

A fired heater burns fuel in a firebox to heat process fluid in radiant and convection tubes. Low-NOx and ultra-low-NOx burners limit emissions by fuel staging, delayed mixing and internal flue gas recirculation.

```mermaid
flowchart LR
    FUEL["Fuel and air fired in burners<br/><small>burners</small>"]
    RAD["Radiant section heats tubes by radiation<br/><small>radiant tubes, firebox</small>"]
    CONV["Convection section recovers heat from flue gas<br/><small>convection tubes</small>"]
    STACK["Flue gas leaves through the stack; excess oxygen is measured there<br/><small>stack, O2 analyser</small>"]
    FUEL --> RAD
    RAD --> CONV
    CONV --> STACK
```

**Key equipment:** burners, radiant tubes, convection tubes, refractory, stack.

**Performance:**
- ultra-low-NOx burner guaranteed emission: 18-25 ppm at 3% O2; typically guaranteed range, depends on fuel and furnace conditions; ClearSign white paper. [source](https://clearsign.com/wp-content/uploads/2019/10/Duplex-for-Refinery-Process-Heaters.Rev_.3-18-2015-1.pdf)
- claimed thermal efficiency gain from Duplex: 2-4 % (vendor claim); ClearSign's own analysis, not independent. [source](https://clearsign.com/wp-content/uploads/2019/10/Duplex-for-Refinery-Process-Heaters.Rev_.3-18-2015-1.pdf)
- ultra-low-NOx burner emission guarantee: 18-25 ppm at 3% O2; Vendor guarantee of 18-25 ppm depending on fuel and furnace conditions - a manufacturer claim, not independent test data.. [source](https://clearsign.com/wp-content/uploads/2019/10/Duplex-for-Refinery-Process-Heaters.Rev_.3-18-2015-1.pdf)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28; vendor quotes only. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28; ubiquitous equipment. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. no open TRL table found (IEA ETP guide checked 2026-10-28). Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://clearsign.com/wp-content/uploads/2019/10/Duplex-for-Refinery-Process-Heaters.Rev_.3-18-2015-1.pdf), [2](https://www.api.org/~/media/files/publications/whats%20new/535%20e3%20pa.pdf). Last reviewed 2026-11-17.

## Mechanical seals, magnetic bearings and integrated motor-compressors
<a id="rot-seals-bearings-motor-compressors"></a>

Seals keep process gas inside a machine; dry gas seals and labyrinth seals suit compressors, and spring-energised seals handle extreme temperature and pressure. Magnetic bearings and integrated motor-compressors remove oil systems and shaft seals.

```mermaid
flowchart LR
    SEAL["Fit end-face or dry gas seals at the shaft<br/><small>dry gas seal</small>"]
    BRG["Support the rotor on magnetic or conventional bearings<br/><small>bearings</small>"]
    INT["Optionally integrate motor and compressor in one sealed casing<br/><small>integrated motor-compressor</small>"]
    SEAL --> BRG
    BRG --> INT
```

**Key equipment:** dry gas seal, labyrinth seal, spring-energised seal, magnetic bearing, integrated motor-compressor.

**Performance:**
- rating of an integrated motor-compressor on magnetic bearings: 11.5 MW; Two 11.5 MW HOFIM motor-compressor units on SKF magnetic bearings, operating 300 m below sea level.. [source](https://www.offshore-energy.biz/2017/08/18/asgard-subsea-compression-system-becomes-field-proven-technology)

**Missing inputs:**
- seal leakage rates and pressure limits (API 682, dry gas seals) (other): Not stated on the page. Where: OEM seal datasheets (open). Next: Add limits with source.
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Mechanical_seal), [2](https://www.api.org/~/media/files/publications/whats%20new/617_e8%20pa.pdf). Last reviewed 2026-11-17.

## Pressure vessels, reactors and cryogenic tanks
<a id="rot-pressure-vessels-reactors-tanks"></a>

Vessels hold gas or liquid at a pressure different from ambient; the wall carries the load in tension. Design is governed by codes such as ASME BPVC and the EU Pressure Equipment Directive.

```mermaid
flowchart LR
    DES["Design to a code (ASME BPVC, EN 13445)<br/><small>design code</small>"]
    FAB["Fabricate shell, heads and nozzles<br/><small>retro-vendor-shell-operator-35, heads</small>"]
    TEST["Hydrostatic test at 1.5 times working pressure<br/><small>test rig</small>"]
    STAMP["Inspector signs off; nameplate with U-stamp"]
    DES --> FAB
    FAB --> TEST
    TEST --> STAMP
```

**Key equipment:** retro-vendor-shell-operator-35, heads, nozzles, relief valves and rupture discs, supports.

**Performance:**
- hydrostatic test pressure: 1.5 times working pressure; as stated for pressure vessels. [source](https://en.wikipedia.org/wiki/Pressure_vessel)
- design boil-off rate, full-containment LNG tank: 0.05 % of tank volume per day; 0.05 vol%/day for a 9% nickel-steel inner-tank full-containment design.. [source](http://large.stanford.edu/publications/coal/references/docs/add10896.pdf)

**Missing inputs:**
- fabricators of pressure vessels, reactors and cryogenic tanks (suppliers): The sources read name no suppliers for this technology. Where: Fabricator pages (open). Next: Add suppliers from vendor pages, with the product each supplies.
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Pressure_vessel). Last reviewed 2026-11-17.

## Reciprocating and screw compressors
<a id="rot-reciprocating-screw-compressors"></a>

Positive-displacement machines: crank-driven pistons in cylinders compress gas in a reciprocating compressor, while meshing rotors do so in a screw compressor.

```mermaid
flowchart LR
    SUCT["Gas enters suction manifold<br/><small>suction manifold</small>"]
    COMP["Piston compresses gas in the cylinder<br/><small>piston, cylinder, crankshaft</small>"]
    DISCH["Compressed gas discharged<br/><small>discharge valves</small>"]
    SUCT --> COMP
    COMP --> DISCH
```

**Key equipment:** pistons, crankshaft, cylinders, valves, coolers and pulsation dampers.

**Performance:**
- multistage discharge pressure: up to 34.5 MPa (up to about); 5,000 psig stated for multistage reciprocating compressors. [source](https://en.wikipedia.org/wiki/Reciprocating_compressor)
- suction volume range, rotary screw compressors: 300-60000 m3/h; Rotary screw compressors cover 300-60,000 m3/h suction volume (176-35,310 acfm). A pressure limit is not stated in the paper.. [source](https://oaktrust.library.tamu.edu/bitstreams/826c5eb1-2ee6-43dc-8635-42377bca95cb/download)

**Missing inputs:**
- reciprocating and screw compressor OEMs (suppliers): The sources read name no suppliers for this technology. Where: OEM pages (open). Next: Add suppliers from vendor pages, with the product each supplies.
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Reciprocating_compressor). Last reviewed 2026-11-17.

## Shell-and-tube, plate and printed-circuit heat exchangers
<a id="rot-heat-exchangers"></a>

Heat moves between two fluids across a wall. Shell-and-tube units suit high pressure and temperature, plate exchangers are compact, and plate-and-fin types are lighter. Counter-current flow is the most effective arrangement.

```mermaid
flowchart LR
    HOT["Hot fluid enters one side of the exchanger<br/><small>inlet nozzle</small>"]
    XFER["Heat transfers across tubes or plates<br/><small>tube bundle, plates</small>"]
    COLD["Cold fluid leaves heated<br/><small>outlet nozzle</small>"]
    HOT --> XFER
    XFER --> COLD
```

**Key equipment:** tube bundle, tube sheets, baffles, plates and gaskets, fins.

**Performance:**
- counter-current effectiveness: 70-90 %; stated for counter-flow designs; cross-flow in air is 50 to 70%. [source](https://en.wikipedia.org/wiki/Heat_exchanger)
- shell-and-tube typical duty: 30 bar and above, 260 degC and above; typical conditions where shell-and-tube is used, as stated. [source](https://en.wikipedia.org/wiki/Heat_exchanger)
- printed-circuit heat exchanger (PCHE) design envelope (Heatric): 900-1255 bar design pressure (exceeding 900, capability to about 1,000) and kelvin design temperature (76 K to 1,255 K); unit weights 1 kg to 60 t; Heatric PCHE characteristics: diffusion-bonded blocks with unit weight 1 kg-60 t, maximum design pressure exceeding 900 bar, design temperature 76 K-1,255 K; Parker material cites pressure capabilities up to 1,000 bar. [source](https://ph.parker.com/de/en/product-list/heatric-printed-circuit-heat-exchanger)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28; vendor quotes only. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28; ubiquitous equipment. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. no open TRL table found (IEA ETP guide checked 2026-10-28). Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Heat_exchanger). Last reviewed 2026-10-29.

## Steam turbines and expanders
<a id="rot-steam-turbines-expanders"></a>

A steam turbine extracts thermal energy from pressurised steam in several stages and converts it to shaft work, often driving a generator, pump or compressor.

```mermaid
flowchart LR
    STEAM["Pressurised steam enters through throttle and governor valves<br/><small>throttle valve</small>"]
    EXP["Steam expands through impulse and reaction stages<br/><small>nozzles, blades</small>"]
    SHAFT["Rotor drives the load<br/><small>rotor</small>"]
    EXH["Exhaust steam condensed or used as process steam<br/><small>condenser</small>"]
    STEAM --> EXP
    EXP --> SHAFT
    SHAFT --> EXH
```

**Key equipment:** rotor, nozzles and blades, casing, governor and valves, condenser.

**Performance:**
- isentropic efficiency: 20-90 %; range stated, depending on application. [source](https://en.wikipedia.org/wiki/Steam_turbine)
- unit size: 0.75-1.5e+06 kW (from under 0.75 kW up to 1,500 MW); range of units built, as stated. [source](https://en.wikipedia.org/wiki/Steam_turbine)
- isentropic efficiency, gas turboexpander: 85 %; The compendium's worked power-recovery example uses 85% turboexpander efficiency.. [source](https://www.ipieca.org/resources/energy-efficiency-compendium/gas-turboexpanders-2023)

**Costs:**
- maintenance cost: 0.005 USD per kWh; typical value as stated; dollar year not stated. [source](https://en.wikipedia.org/wiki/Steam_turbine)

**Missing inputs:**
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. IEA ETP Guide (July 2026) has no matching entry (searched 'steam turbine', 'turboexpander', 'expander'); 2026-10-28 Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Steam_turbine). Last reviewed 2026-11-17.

## Valves and actuators
<a id="rot-valves-actuators"></a>

A control valve varies the flow passage as directed by a controller signal; an actuator moves the valve and a positioner confirms its position. Air-actuated valves are most common.

```mermaid
flowchart LR
    SIG["Controller signal sent to the positioner<br/><small>4-20 mA signal</small>"]
    ACT["Actuator moves the valve stem or shaft<br/><small>actuator, positioner</small>"]
    FLOW["Valve changes flow passage<br/><small>valve body</small>"]
    SIG --> ACT
    ACT --> FLOW
```

**Key equipment:** valve body (globe, ball, butterfly), actuator, positioner.

**Performance:**
- pneumatic signal range: 20.7-103 kPa (3 to 15 psig); travel of 0 to 100%. [source](https://en.wikipedia.org/wiki/Control_valve)
- electrical signal range: 4-20 mA; industry standard signal. [source](https://en.wikipedia.org/wiki/Control_valve)

**Missing inputs:**
- emissions performance and fugitive standards (ISO 15848, API 624) (other): Not covered. ISO 15848 (fugitive emissions: performance of valve stem sealing) and API 624 (rising-stem valve fugitive testing) are the governing standards; their class tables are paywalled text, 2026-10-28. Where: API and ISO summaries (open). Next: Add fugitive-emission classes with source.
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Control_valve), [2](https://en.wikipedia.org/wiki/Actuator). Last reviewed 2026-10-29.
