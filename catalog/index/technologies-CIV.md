# CIV technology options

10 technologies, from commercial to lab stage. Generated from catalog/technologies/; every figure links to its source.

| Technology | Category | Maturity | TRL | Suppliers | Cost figures |
| --- | --- | --- | --- | --- | --- |
| [Blast-resistant buildings](#civ-blast-resistant-buildings) | Protective structures | commercial |  | RedGuard (blast-resistant modular buildings) |  |
| [FPSO and floating production structures](#civ-floating-structures-fpso) | Offshore structures | commercial |  | SBM Offshore (FPSO lease and operate); Modec (FPSO EPC and operation); Yinson Production (FPSO EPC and operation) |  |
| [Fixed platform topsides and substructures](#civ-offshore-platform-structures) | Offshore structures | commercial |  | Saipem (platform EPC and installation); McDermott (platform EPC and installation); Seatrium (topsides fabrication); Samsung Heavy Industries (topsides fabrication) | Heavy-lift crane vessel (SSCV) implied average day rate, Saipem 'best in class' fleet (47 contracts awarded since 2003): 370000 USD/day<br>Saipem 7000 day rate, current oil & gas contract: 450000 USD/day<br>Newbuild semi-submersible crane vessel (SSCV) capital cost: 1.5e+09-3e+09 USD<br>Substation installation vessel day rate, typical: 230000 GBP/day<br>Tow-out spread: three anchor-handling vessels (AHVs) combined day rate: 130000 GBP/day<br>Large crane vessel time-and-material rate (severance failure exposure): 500000 USD/day<br>Sleipnir-class heavy-lift vessel day rate (qualitative only): no range recorded<br>Single-lift topsides installation: overall Phase 1 project cost avoided vs multiple-module lift: 1e+09 NOK (approx USD 124 million as quoted in<br>Topside reception, dismantling and recycling contract value (single-lift removal): 5e+08-1.5e+09 NOK (source also quotes USD 52m-155m)<br>FPSO marine installation contract value (14 suction anchors, mooring pre-install, tow-out and hook-up): 3e+08 NOK (source quotes USD 55.1724 million)<br>Suction bucket, reference design (92 t, 40 mm wall), fabrication cost: 238000 EUR |
| [Foundations and piling](#civ-foundations-piling) | Geotechnical | commercial |  | Bauer (piling and ground engineering); Keller (ground improvement) |  |
| [Heavy lift, transport and temporary works](#civ-heavy-lift-temporary-works) | Construction engineering | commercial |  | Mammoet (heavy lift and transport); Sarens (heavy lift and transport); Heerema (offshore heavy lift) |  |
| [Modular construction and industrialised building systems](#civ-modular-construction-ibs) | Construction methods | commercial |  | Kiewit (modular EPC and fabrication); Fluor (modular EPC); Saipem (modular fabrication); CIDB Malaysia (IBS industrialised building system programme) |  |
| [Pipe racks, sleepers and pipe supports](#civ-pipe-racks-supports) | Structures | commercial |  | Anvil (pipe supports); Carpenter & Paterson (pipe supports and hangers); Lisega (pipe supports) |  |
| [Plant structural steel design](#civ-structural-steel-design) | Structures | commercial |  | Bechtel (EPC structural engineering); Fluor (EPC structural engineering); Saipem (EPC structural engineering) |  |
| [Seismic design of process facilities](#civ-seismic-design) | Structures | commercial |  | EPC structural consultants (seismic design services) |  |
| [Structural fireproofing and passive fire protection](#civ-fireproofing-passive-protection) | Passive fire protection | commercial |  | AkzoNobel (Chartek hydrocarbon intumescent coatings); Hempel (fireproofing coatings); Carboline (fireproofing coatings) |  |

## Blast-resistant buildings
<a id="civ-blast-resistant-buildings"></a>

Occupied buildings inside blast overpressure range are engineered to protect people, not just stand up: energy-absorbing steel or reinforced concrete construction, controlled response (ductile, repairable deformation rather than brittle failure), protected openings, and anchored doors and HVAC. Design starts from a siting study and quantified overpressure/impulse from dispersion and explosion modelling (API RP 752/753 onshore; temporary refuge criteria offshore), then verifies member response against that loading.

```mermaid
flowchart LR
    SIT["Siting study quantifies overpressure and impulse at each occupied building<br/><small>QRA models</small>"]
    DSN["Building designed for the design blast with acceptable response limits<br/><small>blast analysis</small>"]
    FAB["Module or building fabricated and certified<br/><small>blast modules</small>"]
    MAI["Occupancy controls keep people outside the blast zone where possible<br/><small>siting management</small>"]
    SIT --> DSN
    DSN --> FAB
    FAB --> MAI
```

**Key equipment:** blast-rated steel modules, reinforced concrete construction, blast doors, protected HVAC.

**Performance:**
- blast overpressure rating: 1-8 psi; Modules rated to 8 psi overpressure; lightweight blast panels held to 3 lb/ft2 (14.6 kg/m2) under FM DS 1-44.. [source](https://structures.atco.com/en-ca/industrial/blast-resistant-modules.html)

**Missing inputs:**
- capital cost per square metre of blast-resistant building by overpressure rating, with dollar year and basis (costs): No source read so far gives a cost figure for this construction technology; the card was authored from standards-body and vendor material that describes method, not price. Where: Blast-rated modular building vendors (budget quotes per m2 by kPa rating); Offshore and petrochemical shelter vendors. Next: Add a figure with metric, range, unit, dollar year, basis and source.
- named reference projects with structure type, scale and country (reference_plants): The card cites no named project, so the technology rests on method description alone. Its reference-plant register was empty at the 2026-11-14 audit. Where: Named projects with structure type, capacity and country (the projects layer carries 239 records); Operator and contractor press releases for awarded structures. Next: Add two or three named projects with country, scale, status and source.
- TRL with a cited source (trl): No agency TRL exists for civil and structural works. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://www.hse.gov.uk/comah/), [2](https://en.wikipedia.org/wiki/Blast_resistance). Last reviewed 2026-11-17.

## FPSO and floating production structures
<a id="civ-floating-structures-fpso"></a>

Floating production systems keep process plant on a floating hull: converted tankers or newbuild FPSOs, semi-submersibles or spar hulls, held by moorings or dynamic positioning. Turret-moored FPSOs weathervane into the environment with a swivel stack carrying fluids, power and signals; spread-moored units suit calm or unidirectional seas. Hull design, station-keeping, riser and umbilical dynamics, and motion effects on process equipment (sloshing, level control, rotating equipment limits) define the engineering.

```mermaid
flowchart LR
    HUL["Hull built or converted with topsides integration<br/><small>shipyard</small>"]
    MOO["Mooring system designed, pre-laid and hooked up<br/><small>mooring lines, turret</small>"]
    RIS["Risers and umbilicals connected, flexible or rigid<br/><small>risers, swivel stack</small>"]
    PRO["Production, offloading and ballast operations managed around weather<br/><small>offloading systems</small>"]
    HUL --> MOO
    MOO --> RIS
    RIS --> PRO
```

**Key equipment:** hull, mooring system, turret and swivel stack, risers, offloading systems.

**Performance:**
- MODEC FPSO project experience: 59 units in 20 countries; MODEC FPSO Projects experience page states 59 units in 20 countries (delivered/operated fleet). [source](https://www.modec.com/)

**Reference plants:**
- Singapore/Malaysia tank construction service footprint, Singapore: ; operating. [source](https://www.l-vision.com/services/cid/6449/sid/55671/api-650-tank-construction-erection-in-singapore-malaysia-equipment-design-and-fabrication)
- Lumut Maritime Terminal 2 (LMT2), Batu Undan, Perak, Malaysia, Malaysia: ; operating. [source](https://shibata-fender.team/en/news/news-detail/optimizing-the-fender-design-for-lmt2-at-port-of-lumut-malaysia.html)
- Kebabangan Northern Hub (Sabah, Malaysia), Malaysia: ; operating. [source](https://vantrisenergy.com/services/engineering-construction/track-record)

**Missing inputs:**
- conversion and new-build capex for an FPSO hull and topside structure, with dollar year and basis (costs): No source read so far gives a cost figure for this construction technology; the card was authored from standards-body and vendor material that describes method, not price. Where: Published FPSO contract award values from operators and shipyards; SBM Offshore and MODEC annual reports. Next: Add a figure with metric, range, unit, dollar year, basis and source.
- TRL with a cited source (trl): No agency TRL exists for civil and structural works. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://www.sbmoffshore.com/), [2](https://www.offshore-mag.com/). Last reviewed 2026-11-16.

## Fixed platform topsides and substructures
<a id="civ-offshore-platform-structures"></a>

Fixed offshore platforms combine a substructure (welded steel jacket, or concrete gravity-base structure) founded on or pinned to the seabed with a topsides deck carrying drilling, production and power. Jackets are launched or lifted in place and piled through legs; topsides are built as integrated or modularised decks and set by float-over or lift. Design is governed by ISO 19902 (steel) and structural reliability against extreme wave, wind and fatigue loads; weight control and deck elevation against air gap are the persistent constraints.

```mermaid
flowchart LR
    FAB["Jacket fabricated and launched or transported to site<br/><small>fabrication yard, launch barge</small>"]
    PIE["Jacket levelled and pinned with foundation piles<br/><small>piling spreads</small>"]
    TOP["Topsides integrated or modularised, set by lift or float-over<br/><small>crane vessels, float-over barges</small>"]
    HKP["Hook-up, commissioning and first production<br/><small>hook-up crews</small>"]
    FAB --> PIE
    PIE --> TOP
    TOP --> HKP
```

**Key equipment:** steel jacket, foundation piles, topsides modules, conductor guides, boat landings and riser guards, steel jackets, monopiles, suction-bucket jackets, topsides, scour protection, cathodic protection, structural health monitoring, wellhead platform jacket, X-mas tree deck, wellhead control panel, flare boom, bridge link, jacket substructure, concrete GBS, semi-submersible platform, SPAR platform, TLP, jack-up platform, pontoon/barge platform, float-over topside installation, heavy-lift installation, suction bucket foundation, flare stack/boom, process piping, diesel genset, solar power, umbilical and riser.

**Performance:**
- jacket weight against water depth: 14000 t at 105 m water depth; A 14,000 t steel jacket installed in 105 m of water.. [source](https://fgg-web.fgg.uni-lj.si/~/pmoze/esdep/master/wg15a/l0900.htm)

**Costs:**
- Heavy-lift crane vessel (SSCV) implied average day rate, Saipem 'best in class' fleet (47 contracts awarded since 2003): 370000 USD/day; Deutsche Bank modelled implicit day rates from 47 Saipem offshore construction contracts since 2003; modelling assumes installation represents 35% or 45% of reported contract value and OPEX $100k/day for best-in-class assets. Source is an analyst model, not a contracted rate.  Dollar year not stated.. [source](https://www.borsaitaliana.it/mediasource/star/db/pdf/88483.pdf)
- Saipem 7000 day rate, current oil & gas contract: 450000 USD/day; Quoted by David Carr (joint CEO, Zero-C) in Breakbulk Magazine as the rate the Saipem 7000 was 'on' in oil and gas, well above wind-sector rates. Vessel one of four able to install 3,000-4,000 t pyramid jackets in >100 m water.  Dollar year not stated.. [source](https://breakbulk.com/articles/too-many-turbines-too-few-vessels)
- Newbuild semi-submersible crane vessel (SSCV) capital cost: 1.5e+09-3e+09 USD; Capital investment stated for a new SSCV with 3-4 year construction time at Samsung/Hyundai/DSME; used to explain why speculative SSCV orders are deterred.  Dollar year not stated.. [source](https://offshoreindustry.co.uk/offshore-heavy-lift-2026-crane-vessel-scarcity-sscv-market-dynamics-and-the-wind-sector-collision/)
- Substation installation vessel day rate, typical: 230000 GBP/day; Cost of the substation installation vessel, included in the substation installation contract; 1,000 MW floating wind reference project, 100 m water depth.. [source](https://guidetofloatingoffshorewind.com/guide/i-installation-and-commissioning/i-1-offshore-substation-installation/i-1-1-substation-installation-vessel/)
- Tow-out spread: three anchor-handling vessels (AHVs) combined day rate: 130000 GBP/day; Tow-out of assembled floating wind turbine: one primary towing AHV (>=200 t bollard pull) plus two trailing AHVs; included in the floating turbine installation contract.. [source](https://guidetofloatingoffshorewind.com/guide/i-installation-and-commissioning/i-6-floating-offshore-wind-turbine-installation/i-6-1-tow-out/)
- Large crane vessel time-and-material rate (severance failure exposure): 500000 USD/day; 'Time and material rates for large crane vessels can exceed $500,000 dollars per day' — used to explain cost exposure if a pile or conductor severance fails and delays the vessel spread.  Dollar year not stated.. [source](https://www.bsee.gov/sites/bsee.gov/files/2023-03/738aa1%5B1%5D.pdf)
- Sleipnir-class heavy-lift vessel day rate (qualitative only): no range recorded; Source states only 'Rates for vessels like Sleipnir usually amount to several hundred thousand dollars a day.' No number is published — recorded as a gap, not converted to a figure.  Dollar year not stated.. [source](https://www.heavyliftpfi.com/shipping/2019/09/09/heeremas-sleipnir-sets-new-world-record-lifting-15300-tonnes/)
- Single-lift topsides installation: overall Phase 1 project cost avoided vs multiple-module lift: 1e+09 NOK (approx USD 124 million as quoted in; Equinor said the single-lift approach trimmed three months off the Johan Sverdrup Phase 1 schedule and reduced overall cost by around NOK1 billion; total Phase 1 project cost quoted as $10.7 billion; single lift also cut ~1 million offshore man-hours.  Dollar year not stated.. [source](https://www.offshore-mag.com/field-development/article/16762279/pioneering-spirit-confirms-prowess-with-first-major-topsides-lift-at-johan-sverdrup)
- Topside reception, dismantling and recycling contract value (single-lift removal): 5e+08-1.5e+09 NOK (source also quotes USD 52m-155m); Aker Solutions letter of intent from Allseas for preparatory work, reception, dismantling and recycling of ~50,000 t Statfjord A topside at Stord; excludes the offshore lift by Pioneering Spirit. 'Sizeable' contract = NOK500m-1.5bn by Aker's own definition.  Dollar year not stated.. [source](https://splash247.com/allseas-taps-aker-solutions-for-massive-topside-dismantling-job/)
- FPSO marine installation contract value (14 suction anchors, mooring pre-install, tow-out and hook-up): 3e+08 NOK (source quotes USD 55.1724 million); DOF Subsea Norway contract from Eni Norge, July 2011-December 2013: fabrication and installation of 14 suction anchors, pre-installation of bottom chain, polyester line and buoyancy elements, temporary mooring outside Hammerfest, final tow-out and field hook-up.  Dollar year not stated.. [source](https://www.offshore-energy.biz/2011/07/11/norway-dof-subsea-gets-contract-for-goliat-fpso-marine-installation-activities)
- Suction bucket, reference design (92 t, 40 mm wall), fabrication cost: 238000 EUR; Reference suction bucket with wall thickness 40 mm and weight 92 t; cost benchmark for comparison in EUDP project on industrial-scale suction buckets.  Dollar year not stated.. [source](https://eudp.dk/files/slutrapporter/64015-0625_slutrapport_rev2018-08-28.pdf)

**Reference plants:**
- Thunder Horse PDQ dry transport (not floating installation), United States: ; operating. [source](https://en.wikipedia.org/wiki/Heavy-lift_ship)
- Thunder Horse PDQ transport, United States: ; operating. [source](https://en.wikipedia.org/wiki/Heavy-lift_ship)
- Johan Sverdrup riser platform, Norway: ; operating. [source](https://news.cision.com/aker-solutions-asa/r/aker-solutions-delivers-large-johan-sverdrup-module,c3380312)

**Missing inputs:**
- jacket and topside fabrication cost per tonne, with dollar year and basis (costs): No source read so far gives a cost figure for this construction technology; the card was authored from standards-body and vendor material that describes method, not price. Where: Published EPC contract award values for fixed platforms; Fabrication yard public order books. Next: Add a figure with metric, range, unit, dollar year, basis and source.
- TRL with a cited source (trl): No agency TRL exists for civil and structural works. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Oil_platform), [2](https://www.offshore-mag.com/). Last reviewed 2026-11-24.

## Foundations and piling
<a id="civ-foundations-piling"></a>

Foundations transfer structural loads to the ground safely and within settlement limits. Shallow footings serve competent soils; driven or bored piles take loads past weak layers; ground improvement (stone columns, deep soil mixing, preloading) treats marginal ground instead of deep foundations. Site investigation drives everything — boreholes, SPT/CPT profiles, groundwater — and equipment foundations add dynamic checks for machines, plus settlement and vibration limits.

```mermaid
flowchart LR
    INV["Geotechnical investigation characterises strata and groundwater<br/><small>boreholes, CPT rigs</small>"]
    SEL["Foundation type chosen: shallow, deep or ground improvement<br/><small>design studies</small>"]
    EXE["Piles driven or bored, footings cast, ground improved<br/><small>piling rigs, vibro rigs</small>"]
    TST["Load or integrity tests verify capacity<br/><small>pile testing</small>"]
    INV --> SEL
    SEL --> EXE
    EXE --> TST
```

**Key equipment:** driven steel and concrete piles, bored piles, vibro and stone columns, pile caps, driven precast piles, bored CFA piles, micropiles, ground improvement, geotechnical investigation.

**Performance:**
- pile productivity by pile type: 2-22 piles/day at 16 m depth; 22 driven H piles per day against 11 CFA and 2 bored 600 mm piles per day; a 2 m bored pile can exceed 5,000 kN.. [source](https://methvin.co/production-rates/foundation/piling-productivities/piling-productivities)

**Missing inputs:**
- cost per pile metre and per cubic metre of foundation concrete, with dollar year and basis (costs): No source read so far gives a cost figure for this construction technology; the card was authored from standards-body and vendor material that describes method, not price. Where: Geotechnical contractor schedules of rates; CIDB Malaysia piling and foundation rates. Next: Add a figure with metric, range, unit, dollar year, basis and source.
- named reference projects with structure type, scale and country (reference_plants): The card cites no named project, so the technology rests on method description alone. Its reference-plant register was empty at the 2026-11-14 audit. Where: Named projects with structure type, capacity and country (the projects layer carries 239 records); Operator and contractor press releases for awarded structures. Next: Add two or three named projects with country, scale, status and source.
- TRL with a cited source (trl): No agency TRL exists for civil and structural works. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Deep_foundation). Last reviewed 2026-11-24.

## Heavy lift, transport and temporary works
<a id="civ-heavy-lift-temporary-works"></a>

Heavy lift and transport engineering plans how very large loads are lifted, rolled or floated into position: engineered rigging, crane or gantry selection, ground bearing assessments, SPMT trailer configurations, transport surveys and lifts supervised by independent checking engineers. Temporary works — cradle supports, lifting frames, hauling systems, shoring — are designed, certified and inspected like permanent structures. Success is almost entirely preparation: surveys, simulations and rehearsals before the load moves.

```mermaid
flowchart LR
    SUR["Route and lift-site surveys, ground bearing and clearance checks<br/><small>surveys</small>"]
    PLN["Lift plan: crane or gantry, rigging, load path and contingency<br/><small>lift studies</small>"]
    TW["Temporary works designed, certified and inspected<br/><small>lifting frames, shoring</small>"]
    EXE["Transport and lift executed with weather and hold points<br/><small>cranes, SPMTs</small>"]
    SUR --> PLN
    PLN --> TW
    TW --> EXE
```

**Key equipment:** crawler cranes, SPMT self-propelled modular transporters, gantry systems, engineered rigging.

**Performance:**
- load-out weight by method: 33000 t; 33,000 t floating production unit weighed, jacked and loaded out on strand jacks and skid tracks.. [source](https://www.mammoet.com/cases/topsides-load-out-streamlined-with-mega-jack-and-weighing-solution)

**Missing inputs:**
- crane and heavy-lift vessel day rates, with dollar year and basis (costs): No source read so far gives a cost figure for this construction technology; the card was authored from standards-body and vendor material that describes method, not price. Where: Heavy-lift contractor published day rates and charter rates; Offshore installation vessel charter market reports. Next: Add a figure with metric, range, unit, dollar year, basis and source.
- named reference projects with structure type, scale and country (reference_plants): The card cites no named project, so the technology rests on method description alone. Its reference-plant register was empty at the 2026-11-14 audit. Where: Named projects with structure type, capacity and country (the projects layer carries 239 records); Operator and contractor press releases for awarded structures. Next: Add two or three named projects with country, scale, status and source.
- TRL with a cited source (trl): No agency TRL exists for civil and structural works. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://www.mammoet.com/), [2](https://en.wikipedia.org/wiki/Self-propelled_modular_transporter). Last reviewed 2026-11-17.

## Modular construction and industrialised building systems
<a id="civ-modular-construction-ibs"></a>

Modular construction moves fabrication from the congested site into controlled workshops: equipment, piping, cable and steel are assembled into transportable modules (skids, multi-storey modules, e-houses), shipped, lifted and connected on site. Benefits are schedule compression, quality, weather independence, lower site headcount and local content limits; the trade-offs are transport envelope limits, module weight for lifting, joint design at every module interface, and early engineering freeze. Industrialised Building Systems (IBS) applies the same offsite logic to buildings — precast components, panelised and volumetric systems — promoted in Malaysia through the CIDB IBS programme with content and scoring rules.

```mermaid
flowchart LR
    MOD["Facility split into modules within transport and lift limits<br/><small>modular layout</small>"]
    FAB["Modules fabricated, piped, cabled and inspected in the yard<br/><small>fabrication yard</small>"]
    SHP["Modules transported by road, barge or vessel<br/><small>SPMTs, heavy transport</small>"]
    INS["Modules set, levelled and interconnects (piping, cable, tie-ins) completed<br/><small>cranes, tie-in spools</small>"]
    MOD --> FAB
    FAB --> SHP
    SHP --> INS
```

**Key equipment:** fabrication yards, SPMT transporters, heavy cranes, module interface joints, formwork and shuttering, precast concrete, scaffolding, cofferdams and temporary works.

**Performance:**
- programme saving versus conventional construction: 30 % construction time; IBS projects save up to 30% of construction time; CIDB case studies show near cost parity.. [source](https://www.e3s-conferences.org/articles/e3sconf/pdf/2014/02/e3sconf_etsdc2014_01009.pdf)

**Missing inputs:**
- cost per square metre of modular or IBS construction against conventional build, with dollar year and basis (costs): No source read so far gives a cost figure for this construction technology; the card was authored from standards-body and vendor material that describes method, not price. Where: CIDB Malaysia IBS cost studies; Modular building fabricators' published rates. Next: Add a figure with metric, range, unit, dollar year, basis and source.
- named reference projects with structure type, scale and country (reference_plants): The card cites no named project, so the technology rests on method description alone. Its reference-plant register was empty at the 2026-11-14 audit. Where: Named projects with structure type, capacity and country (the projects layer carries 239 records); Operator and contractor press releases for awarded structures. Next: Add two or three named projects with country, scale, status and source.
- TRL with a cited source (trl): No agency TRL exists for civil and structural works. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://www.cidb.gov.my/), [2](https://en.wikipedia.org/wiki/Modular_construction). Last reviewed 2026-11-24.

## Pipe racks, sleepers and pipe supports
<a id="civ-pipe-racks-supports"></a>

Pipe racks carry interconnecting piping in tiers along roads and unit boundaries; individual supports (shoes, guides, anchors, spring and constant-effort hangers) carry the pipe's own loads while allowing thermal movement. Rack design ties together pipe stress needs (support spacing, guide positions), civil loads (wind, seismic, friction), and constructability (splice points, tier heights). Expansion loops, guides and anchors are positioned from stress analysis, not civil preference.

```mermaid
flowchart LR
    ROU["Piping routed; rack width, tiers and elevations set<br/><small>3D model</small>"]
    STR["Rack structure designed for piping, wind, seismic and friction loads<br/><small>analysis models</small>"]
    SUP["Support types selected and located with the pipe stress results<br/><small>shoes, guides, springs</small>"]
    DET["Support details and spring settings issued and inspected<br/><small>hangers</small>"]
    ROU --> STR
    STR --> SUP
    SUP --> DET
```

**Key equipment:** rack steelwork, pipe shoes and guides, spring hangers, constant-effort supports, expansion loops.

**Performance:**
- steel intensity per metre of pipe rack: 1728 kg/m; 16 kg/m3 incidence over a 9 m wide, 12 m high three-tier rack, equal to about 1,728 kg per metre run.. [source](https://civilejournal.org/index.php/cej/article/download/2130/pdf/5840)

**Missing inputs:**
- cost per metre of pipe rack (steel-only and erected), with dollar year and basis (costs): No source read so far gives a cost figure for this construction technology; the card was authored from standards-body and vendor material that describes method, not price. Where: EPC structural steel rates from published project cost studies; Pipe rack module fabricators' published rates. Next: Add a figure with metric, range, unit, dollar year, basis and source.
- named reference projects with structure type, scale and country (reference_plants): The card cites no named project, so the technology rests on method description alone. Its reference-plant register was empty at the 2026-11-14 audit. Where: Named projects with structure type, capacity and country (the projects layer carries 239 records); Operator and contractor press releases for awarded structures. Next: Add two or three named projects with country, scale, status and source.
- TRL with a cited source (trl): No agency TRL exists for civil and structural works. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Pipe_rack). Last reviewed 2026-11-17.

## Plant structural steel design
<a id="civ-structural-steel-design"></a>

Process plants are steel frames carrying piping, equipment, platforms and loads under gravity, wind, thermal, seismic and blast demands. Designers size members and connections to structural steel codes (EN 1993, AISC 360, ISO 19902 offshore) with deflection and vibration limits that matter as much as strength: pipe rack spans, equipment nozzle flexibility and platform vibration all drive the geometry. Hot-rolled sections dominate onshore; plate girders, tubulars and cast nodes dominate offshore.

```mermaid
flowchart LR
    LDG["Loads gathered: dead, live, piping, wind, seismic, thermal, blast<br/><small>load models</small>"]
    FRM["Arrangement set: bays, bracing, support locations aligned with piping and access<br/><small>layout</small>"]
    DSN["Members and connections designed to code with serviceability checks<br/><small>analysis models</small>"]
    DET["Detailing, galvanising/painting, and connection design for fabrication<br/><small>detail drawings</small>"]
    LDG --> FRM
    FRM --> DSN
    DSN --> DET
```

**Key equipment:** hot-rolled beams and columns, bracing, base plates and anchors, gratings and handrails, piling rigs, structural steel sections, high-strength bolts, SPMT heavy transport, passive fire protection, seismic isolators.

**Performance:**
- steel erection productivity: 1.5-1.68 t per worker-day; AISC case-study building: 400 t with 7 workers in 38 days (1.5 t/worker-day); Empire State reached 1.68 t/worker-day, with low-rise frames at 50-60 kg/m2.. [source](https://www.construction-physics.com/p/construction-productivity-structural)

**Missing inputs:**
- erected cost per tonne of structural steel, with dollar year and basis (costs): No source read so far gives a cost figure for this construction technology; the card was authored from standards-body and vendor material that describes method, not price. Where: Quantity-surveyor and steel-fabricator price guides (structural steel per tonne, erected); Malaysian steel fabricator and CIDB schedule-of-rates data. Next: Add a figure with metric, range, unit, dollar year, basis and source.
- named reference projects with structure type, scale and country (reference_plants): The card cites no named project, so the technology rests on method description alone. Its reference-plant register was empty at the 2026-11-14 audit. Where: Named projects with structure type, capacity and country (the projects layer carries 239 records); Operator and contractor press releases for awarded structures. Next: Add two or three named projects with country, scale, status and source.
- TRL with a cited source (trl): No agency TRL exists for civil and structural works. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://www.hse.gov.uk/electricity/), [2](https://en.wikipedia.org/wiki/Structural_steel). Last reviewed 2026-11-24.

## Seismic design of process facilities
<a id="civ-seismic-design"></a>

In seismic regions, structures, equipment, piping and their connections are designed for earthquake demands: site-specific hazard analysis, response spectrum or time-history analysis, anchorage and support design for equipment, and settlement or fault-movement checks for tanks and pipelines. Codes (ASCE 7, EN 1998, and industry guides such as ASCE 4 and API 650 Appendix E) tier the objectives — keep safety systems functional, prevent release of hazardous inventory, allow economic damage elsewhere. Performance-based methods and base isolation are used where downtime cost dominates.

```mermaid
flowchart LR
    HAZ["Seismic hazard characterised for the site<br/><small>hazard studies</small>"]
    ANL["Structures and equipment analysed for code or project spectra<br/><small>dynamic analysis</small>"]
    DET["Anchorage, supports and connections detailed for the demand<br/><small>anchorage design</small>"]
    VER["Qualification by analysis, test or experience documented<br/><small>qualification reports</small>"]
    HAZ --> ANL
    ANL --> DET
    DET --> VER
```

**Key equipment:** anchorage systems, base isolators, seismic qualification test facilities.

**Performance:**
- seismic cost premium, steel special moment frames: 6-16 % of building cost; Risk Category IV against II on high-seismic sites (SDC D+, SDS 0.33g and above), greatest around eight storeys.. [source](https://ej.aisc.org/index.php/engj/article/download/1208/1207/1207)

**Missing inputs:**
- engineering cost and structural premium of seismic design, with dollar year and basis (costs): No source read so far gives a cost figure for this construction technology; the card was authored from standards-body and vendor material that describes method, not price. Where: Structural engineering fee benchmarks; Cost studies of seismic design premiums. Next: Add a figure with metric, range, unit, dollar year, basis and source.
- named reference projects with structure type, scale and country (reference_plants): The card cites no named project, so the technology rests on method description alone. Its reference-plant register was empty at the 2026-11-14 audit. Where: Named projects with structure type, capacity and country (the projects layer carries 239 records); Operator and contractor press releases for awarded structures. Next: Add two or three named projects with country, scale, status and source.
- TRL with a cited source (trl): No agency TRL exists for civil and structural works. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Earthquake_engineering). Last reviewed 2026-11-17.

## Structural fireproofing and passive fire protection
<a id="civ-fireproofing-passive-protection"></a>

Passive fire protection keeps steel below its critical temperature and confines fire by barriers without any active system: cementitious and epoxy intumescent coatings on structure, fire-rated walls, doors and dampers, deck insulation offshore, and fire-protected cabling or trays. Protection classes follow hydrocarbon fire curves (UL 1709 rather than cellulosic) for process zones; the design allocates fireproofing from fire modelling and layout (API 2218 guidance), and inspection regimes track coating condition because PFP failure is invisible until it is needed.

```mermaid
flowchart LR
    MAP["Fire protection mapping allocates ratings from layout and fire scenarios<br/><small>fire models</small>"]
    SEL["Coating or barrier system selected for the fire curve and duration<br/><small>certified systems</small>"]
    APP["Applied on primed, pre-insulated or live-duty steel per system data sheet<br/><small>application crews</small>"]
    INSP["Inspection and repair regime tracks adhesion and thickness<br/><small>inspection records</small>"]
    MAP --> SEL
    SEL --> APP
    APP --> INSP
```

**Key equipment:** cementitious fireproofing, epoxy intumescent coatings, fire-rated barriers and dampers, fireproof cable protection.

**Performance:**
- intumescent coating thickness for a 90-minute rating: 1500 um dry film thickness; 1.50 mm DFT (about 2.6 kg/m2) gives 90 minutes at Hp/A 150.. [source](https://tradecalculator.co.uk/answers/how-much-intumescent-paint)

**Missing inputs:**
- cost per square metre of fire protection (intumescent coating, board, cementitious), with dollar year and basis (costs): No source read so far gives a cost figure for this construction technology; the card was authored from standards-body and vendor material that describes method, not price. Where: Passive fire protection contractors and intumescent coating suppliers' published rates; Fire-test certification body data on thickness versus rating. Next: Add a figure with metric, range, unit, dollar year, basis and source.
- named reference projects with structure type, scale and country (reference_plants): The card cites no named project, so the technology rests on method description alone. Its reference-plant register was empty at the 2026-11-14 audit. Where: Named projects with structure type, capacity and country (the projects layer carries 239 records); Operator and contractor press releases for awarded structures. Next: Add two or three named projects with country, scale, status and source.
- TRL with a cited source (trl): No agency TRL exists for civil and structural works. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://www.hse.gov.uk/comah/), [2](https://en.wikipedia.org/wiki/Fireproofing). Last reviewed 2026-11-17.
