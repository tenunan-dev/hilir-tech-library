# MAT technology options

8 technologies, from commercial to lab stage. Generated from catalog/technologies/; every figure links to its source.

| Technology | Category | Maturity | TRL | Suppliers | Cost figures |
| --- | --- | --- | --- | --- | --- |
| [Coatings and linings](#mat-coatings-linings) | Materials and integrity | commercial |  | Sherwin-Williams (Valspar); Jotun Powder Coatings; 3M; Axalta Coating Systems; AkzoNobel; BASF |  |
| [Corrosion monitoring and chemical inhibition](#mat-corrosion-monitoring-inhibition) | Corrosion management | commercial |  | Emerson (corrosion monitoring (Metal Samples lineage)); Clariant (production chemicals and inhibitors); Nalco Water (Ecolab) (inhibitor programmes) |  |
| [Corrosion under insulation (CUI)](#mat-cui-corrosion-under-insulation) | Inspection and integrity | commercial |  | AkzoNobel (CUI coating systems (Interline lineage)); Waygate Technologies (pulsed eddy current (Eddyfi lineage)); Eddyfi Technologies (pulsed eddy current inspection) |  |
| [Corrosion-resistant alloys and clad pipe](#mat-cra-clad-pipe) | Materials and integrity | commercial |  | Alleima (duplex tube (named in the Wikipedia reference)); Butting (mechanically clad and metallurgically bonded CRA pipe (BuBi lined pipe)); Tenaris (CRA and clad OCTG and line pipe) |  |
| [Drones and robotics for inspection](#mat-drones-robotics-inspection) | Materials and integrity | commercial |  | Terra Drone Indonesia (visual and thermal flare stack inspection); Avestec Technologies (SKYRON tethered UT robot) |  |
| [Non-destructive testing (UT, PAUT, radiography, eddy current)](#mat-ndt) | Materials and integrity | commercial |  | Evident (Olympus) (ultrasonic, phased-array and eddy-current flaw detectors); Eddyfi Technologies (advanced eddy current and UT inspection systems); Waygate Technologies (Baker Hughes) (industrial radiography and computed tomography) |  |
| [Non-metallic and composite equipment](#mat-nonmetallic-composite) | Materials and integrity | commercial |  | Future Pipe Industries (fibreglass (GRP/GRE) pipe systems for oil and gas); Amiantit (FRP pipes and tanks) |  |
| [Risk-based inspection and integrity management](#mat-rbi-integrity) | Materials and integrity | commercial |  | DNV (Synergi Plant RBI software); GE Digital (Meridium) (APM integrity and risk-based inspection software) |  |

## Coatings and linings
<a id="mat-coatings-linings"></a>

Fusion-bonded epoxy is a thermoset powder applied to hot blast-cleaned steel; it melts and cross-links to protect pipe from corrosion. It is a stand-alone coating or the primer in multi-layer polyolefin systems.

```mermaid
flowchart LR
    CLEAN["Remove grease and blast clean<br/><small>blast cabinet</small>"]
    HEAT["Heat steel by induction or oven<br/><small>induction heater</small>"]
    APPLY["Spray powder electrostatically<br/><small>spray guns</small>"]
    CURE["Cure by residual heat"]
    CLEAN --> HEAT
    HEAT --> APPLY
    APPLY --> CURE
```

**Key equipment:** blast equipment, induction heater, powder spray system.

**Performance:**
- application temperature: 180-250 degC; melt and application range. [source](https://en.wikipedia.org/wiki/Fusion_bonded_epoxy_coating)
- stand-alone coating thickness: 250-500 um; standard thickness; others may be specified. [source](https://en.wikipedia.org/wiki/Fusion_bonded_epoxy_coating)
- cathodic disbondment resistance, single-layer FBE: 18 mm disbondment; Acceptance: 28 days at 65 C and -1.5 V gives at most 18 mm (24 h at 65 C and -3.5 V at most 5 mm). Service above 95 C requires re-testing after conditioning 5 C below Tg for 30 days.. [source](https://farsi.msrpco.com/wp-content/uploads/2019/05/standard-iso-21809.pdf)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.
- field-applied pipeline and flowline coating plus internal lining sequence (process): The vessel/structural application sequence is now cited from IOGP S-715 / NORSOK M-501, but that standard explicitly excludes pipeline and flowline coatings, riser sheathing and thermoplastic liners, which is the other half of this card. Where: Licensor process descriptions and textbooks (open). Next: Leave open until a pipeline-coating standard (e.g. ISO 21809) is read.

Sources: [1](https://en.wikipedia.org/wiki/Fusion_bonded_epoxy_coating), [2](http://jip33.iogp.org/wp-content/uploads/2024/05/S-715v2024-05-TRS.pdf). Last reviewed 2026-11-17.

## Corrosion monitoring and chemical inhibition
<a id="mat-corrosion-monitoring-inhibition"></a>

Corrosion risk is managed with a sensing-plus-chemistry loop: coupons and electrical-resistance/linear-polarisation probes give a continuous or periodic corrosion rate alongside UT wall-thickness trending at critical points; the measured environment (water cut, CO2/H2S partial pressure, temperature, flow regime) selects inhibitor chemistry — film-forming amines for condensate and overhead service, imidazolines and phosphate esters for wet gas — injected continuously or batch-wise, with residuals monitored so dose tracks the actual risk rather than a fixed schedule.

```mermaid
flowchart LR
    SEN["Coupons and ER/LPR probes read the actual corrosion rate in the stream<br/><small>corrosion coupons, ER/LPR probes</small>"]
    NDE["UT thickness surveys trend remaining wall at critical locations<br/><small>UT instruments</small>"]
    DOS["Inhibitor selected and dosed from environment and monitored residuals<br/><small>injection skids, chemical tanks</small>"]
    ADJ["Dose adjusted on the measured rate; failures trigger material upgrades<br/><small>chemical injection pumps</small>"]
    SEN --> NDE
    NDE --> DOS
    DOS --> ADJ
```

**Key equipment:** corrosion coupons and holders, ER/LPR probe systems, chemical injection skids, UT thickness instruments.

**Missing inputs:**
- TRL with a cited source (trl): No agency TRL exists for materials classes. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://www.emerson.com/), [2](https://www.iso.org/committee/49690.html). Last reviewed 2026-11-16.

## Corrosion under insulation (CUI)
<a id="mat-cui-corrosion-under-insulation"></a>

Water ingress into insulation creates an invisible electrolyte film against hot or cold steel, producing the most widespread hidden-corrosion mechanism on process plants: pitting and general loss under cladding that looks intact from outside. Management combines risk ranking (temperature band, insulation type, coating age, environment), inspection through insulation with pulsed eddy current where possible and targeted stripping where not, and prevention at the source: high-quality CUI-resistant coatings applied before insulation, sealed cladding, and design that avoids water traps.

```mermaid
flowchart LR
    RNK["Lines risk-ranked for CUI by temperature band, service and coating history<br/><small>risk models</small>"]
    SCN["Screened through insulation with pulsed eddy current; hot spots flagged<br/><small>pulsed eddy current instruments</small>"]
    STR["Targeted insulation stripping and visual/UT confirmation at flagged points<br/><small>UT instruments</small>"]
    PRE["Prevention: CUI coatings, cladding sealed, water traps designed out<br/><small>thermal-spray aluminium, cladding systems</small>"]
    RNK --> SCN
    SCN --> STR
    STR --> PRE
```

**Key equipment:** pulsed eddy current instruments, CUI-resistant coating systems, thermal-spray aluminium, sealed cladding.

**Missing inputs:**
- TRL with a cited source (trl): No agency TRL exists for materials classes. Checked 2026-11-16. Where: IEA ETP Clean Energy Technology Guide (already searched, 634 rows) (open); Sector regulator or industry body publishing a TRL for this class (open). Next: Add the TRL only when an agency publishes one for this technology; do not infer it from 'commercial' maturity. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://www.ampp.org/standards), [2](https://www.iso.org/committee/49690.html). Last reviewed 2026-11-16.

## Corrosion-resistant alloys and clad pipe
<a id="mat-cra-clad-pipe"></a>

Duplex stainless steels combine high chromium and nitrogen with lower nickel, giving chloride resistance and about twice the yield strength of austenitic grades. Cladding bonds a corrosion-resistant layer to a carbon steel base.

```mermaid
flowchart LR
    SELECT["Select grade by PREN and strength<br/><small>alloy selection</small>"]
    FORM["Roll-bond or explosion-bond the cladding, or weld overlay<br/><small>cladding process</small>"]
    FAB["Hot-form, heat treat and weld<br/><small>furnace</small>"]
    INSP["Inspect for sigma phase and defects"]
    SELECT --> FORM
    FORM --> FAB
    FAB --> INSP
```

**Key equipment:** duplex and super-duplex pipe, clad plate and pipe, weld overlay.

**Performance:**
- duplex minimum 0.2% proof strength (22%Cr): 450 MPa; minimum stated; austenitic 304 is about 280 MPa. [source](https://en.wikipedia.org/wiki/Duplex_stainless_steel)
- super-duplex PREN: 38-45 PREN; PREN = %Cr + 3.3 %Mo + 16 %N. [source](https://en.wikipedia.org/wiki/Duplex_stainless_steel)
- embrittlement temperature range: 280-500 degC; especially near 475 degC. [source](https://en.wikipedia.org/wiki/Duplex_stainless_steel)
- minimum as-finished thickness of Alloy 625 weld overlay as CRA cladding: 3 mm overlay; Weld overlay with Alloy 625 (AWS ERNiCrMo3) at a minimum 3 mm as-finished may replace homogeneous corrosion-resistant material.. [source](https://asremavad.com/wp-content/uploads/2019/03/24-norsok-material-selection-m-001.pdf)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Duplex_stainless_steel), [2](https://en.wikipedia.org/wiki/Cladding_(metalworking)), [3](https://www.butting.com/en/products/clad-pipes). Last reviewed 2026-11-17.

## Drones and robotics for inspection
<a id="mat-drones-robotics-inspection"></a>

Multirotor drones with RGB and thermal cameras inspect flare stacks and tanks from a distance; tethered flying robots touch the surface to take ultrasonic thickness readings.

```mermaid
flowchart LR
    PLAN["Plan flight and exclusion zone<br/><small>flight plan</small>"]
    FLY["Fly with camera or contact probe<br/><small>drone, thermal camera, UT probe</small>"]
    REPORT["Produce a contactless inspection report"]
    PLAN --> FLY
    FLY --> REPORT
```

**Key equipment:** multirotor drone, radiometric thermal camera, tethered UT robot.

**Performance:**
- flare stack UT readings per flight: 27 readings in 8 min; vendor case study. [source](https://www.wevolver.com/article/flying-robot-inspects-tanks-pipes-and-flare-stacks)
- tank UT readings per flight: 155 readings in 45 min; vendor case study. [source](https://www.wevolver.com/article/flying-robot-inspects-tanks-pipes-and-flare-stacks)
- tether length: 100 m; vendor spec. [source](https://www.wevolver.com/article/flying-robot-inspects-tanks-pipes-and-flare-stacks)
- inspection cost reduction versus rope access: 70 % cost reduction; Independent academic study: drones cut inspection costs by up to 70% and revenue lost to downtime by up to 90%.. [source](https://www.sciencedirect.com/science/article/pii/S2590123021000025)

**Reference plants:**
- Chevron Duri field flare stacks (Rokan PSC, Sumatra), ID: ; drone inspection reported. [source](https://www.thedronegirl.com/2021/05/19/chevron-terra-drone-indonesia/amp/)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://www.thedronegirl.com/2021/05/19/chevron-terra-drone-indonesia/amp/), [2](https://www.wevolver.com/article/flying-robot-inspects-tanks-pipes-and-flare-stacks), [3](https://www.dnv.com/services/ship-classification-fleet-in-service/drone-surveys-the-safer-and-smarter-way). Last reviewed 2026-11-17.

## Non-destructive testing (UT, PAUT, radiography, eddy current)
<a id="mat-ndt"></a>

NDT evaluates a component without damaging it. Ultrasonic testing reflects sound off flaws; phased array adds beam steering; radiography uses penetrating radiation; eddy current tests surfaces and welds.

```mermaid
flowchart LR
    PLAN["Choose method and qualified personnel<br/><small>procedure</small>"]
    SCAN["Apply UT, PAUT, RT or ECT<br/><small>probes, source</small>"]
    EVAL["Evaluate indications against criteria<br/><small>reports</small>"]
    PLAN --> SCAN
    SCAN --> EVAL
```

**Key equipment:** ultrasonic probes, phased array instrument, X-ray or gamma source, eddy current probes.

**Performance:**
- probability of detection, phased-array ultrasonic testing: 80 % POD at 4.21 mm flaw length; Round-robin on real cracks: 80% POD at 4.21 mm length and 1.41 mm height (a80), reported separately for length and depth.. [source](https://pmc.ncbi.nlm.nih.gov/articles/PMC10649133/)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Nondestructive_testing), [2](https://www.nationalboard.org/SiteDocuments/ASME_SectionV_50thAnniversary.pdf). Last reviewed 2026-11-17.

## Non-metallic and composite equipment
<a id="mat-nonmetallic-composite"></a>

Fibre-reinforced plastics pair glass, carbon or aramid fibres with epoxy, vinyl ester or polyester matrices, made by pultrusion, filament winding or moulding.

```mermaid
flowchart LR
    PREF["Make fibre preform<br/><small>weaving, braiding</small>"]
    MOULD["Wind, pultrude or mould with resin<br/><small>mandrel, die</small>"]
    CURE["Cure at room or elevated temperature<br/><small>oven</small>"]
    PREF --> MOULD
    MOULD --> CURE
```

**Key equipment:** pultruded pipes and profiles, filament-wound pipe and tanks.

**Performance:**
- maximum operating pressure, API 15S-qualified composite line pipe: 3000 psi; Vendor states up to 3,000 psi and 180 F (82.2 C) service; the product is described as API 15S-qualified. ISO 14692 is not referenced.. [source](https://www.bakerhughes.com/onshore-composite-pipe)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Fibre-reinforced_plastic), [2](https://standards.globalspec.com/std/14618835/spec-15s). Last reviewed 2026-11-17.

## Risk-based inspection and integrity management
<a id="mat-rbi-integrity"></a>

RBI ranks equipment by probability of failure (from degradation mechanisms) and consequence so inspection effort goes where risk is highest.

```mermaid
flowchart LR
    PROB["Estimate probability of failure from degradation mechanisms<br/><small>damage models</small>"]
    CONS["Evaluate consequence: safety, economic, environment"]
    RANK["Rank and prioritise inspection<br/><small>risk matrix</small>"]
    PLAN["Set inspection plan and revisit"]
    PROB --> CONS
    CONS --> RANK
    RANK --> PLAN
```

**Key equipment:** RBI software, inspection records.

**Performance:**
- documented inspection-related savings from RBI: 15 USD million over ten years; About USD 15M saved over ten years, built from USD 3.2M maintenance reduction, USD 4.6M risk-reduction and USD 8M from extended turnaround intervals - a vendor case study; dollar year not stated. [source](https://www.aoccorp.com/knowledge/rbi-yields-big-savings)

**Missing inputs:**
- capital cost and operating or unit cost, with dollar year and basis (costs): No open source read so far gives costs for this technology. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: arXiv and open-access journals: techno-economic or review papers (MDPI is blocked by its CDN; use the manual inbox) (catalog: arxiv, open); Licensor and EPC studies; paid cost databases are catalog-only (paid); OSTI.GOV full-text reports from DOE labs: search the technology name plus 'techno-economic' (catalog: osti, open). Next: Look for an open techno-economic study; record each figure with metric, range, unit, dollar year, basis and source.
- named plants or projects with capacity and year (reference_plants): The sources read name no specific plant. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: Licensor and operator press releases for the suppliers listed (open). Next: Add one or two plants with country, capacity and start-up year.
- TRL with a cited source (trl): The IEA ETP Clean Energy Technology Guide has no matching entry. Web-checked 2026-10-28: suppliers recorded where applicable; the remaining performance/cost figures sit in vendor-selector or paywalled-standards material and were not verifiable open. Where: IEA ETP Clean Energy Technology Guide (collected): search for the technology name (catalog: iea-reports, open). Next: Find a TRL table that lists this technology, or leave maturity resting on the evidence on the card. Blocked by: No public TRL table exists for this technology (IEA ETP guide and agency tables checked); do not infer a TRL.

Sources: [1](https://en.wikipedia.org/wiki/Risk-based_inspection), [2](https://inspectioneering.com/feature/mipi/rbi/2). Last reviewed 2026-11-17.
