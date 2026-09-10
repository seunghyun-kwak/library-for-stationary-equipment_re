---
name: Industrial Integrity System
colors:
  surface: '#f8f9ff'
  surface-dim: '#cbdbf5'
  surface-bright: '#f8f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#eff4ff'
  surface-container: '#e5eeff'
  surface-container-high: '#dce9ff'
  surface-container-highest: '#d3e4fe'
  on-surface: '#0b1c30'
  on-surface-variant: '#45464d'
  inverse-surface: '#213145'
  inverse-on-surface: '#eaf1ff'
  outline: '#76777d'
  outline-variant: '#c6c6cd'
  surface-tint: '#565e74'
  primary: '#000000'
  on-primary: '#ffffff'
  primary-container: '#131b2e'
  on-primary-container: '#7c839b'
  inverse-primary: '#bec6e0'
  secondary: '#006398'
  on-secondary: '#ffffff'
  secondary-container: '#5bb8fe'
  on-secondary-container: '#00476e'
  tertiary: '#000000'
  on-tertiary: '#ffffff'
  tertiary-container: '#2a1700'
  on-tertiary-container: '#b87500'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#dae2fd'
  primary-fixed-dim: '#bec6e0'
  on-primary-fixed: '#131b2e'
  on-primary-fixed-variant: '#3f465c'
  secondary-fixed: '#cce5ff'
  secondary-fixed-dim: '#93ccff'
  on-secondary-fixed: '#001d31'
  on-secondary-fixed-variant: '#004b73'
  tertiary-fixed: '#ffddb8'
  tertiary-fixed-dim: '#ffb95f'
  on-tertiary-fixed: '#2a1700'
  on-tertiary-fixed-variant: '#653e00'
  background: '#f8f9ff'
  on-background: '#0b1c30'
  surface-variant: '#d3e4fe'
typography:
  display-lg:
    fontFamily: Inter
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 40px
    letterSpacing: -0.02em
  display-lg-mobile:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '700'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-lg:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.015em
  headline-md:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.005em
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
    letterSpacing: 0em
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
    letterSpacing: 0em
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
    letterSpacing: 0.005em
  label-md:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.02em
  label-sm:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: '600'
    lineHeight: 14px
    letterSpacing: 0.04em
  mono-tag:
    fontFamily: monospace
    fontSize: 12px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.05em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  unit-2xs: 0.125rem
  unit-xs: 0.25rem
  unit-sm: 0.5rem
  unit-md: 0.75rem
  unit-base: 1rem
  unit-lg: 1.5rem
  unit-xl: 2rem
  unit-2xl: 3rem
  gutter-compact: 0.5rem
  gutter-standard: 1rem
  margin-screen: 1.5rem
---

## Brand & Style

This design system delivers an authoritative, standards-compliant interface built specifically for mission-critical petrochemical, offshore, and refinery asset integrity teams. The aesthetic merges enterprise-grade operational clarity with industrial durability, projecting exactitude, non-negotiable safety, and technical rigor.

The target audience comprises plant inspection engineers, non-destructive testing (NDT) specialists, corrosion analysts, and plant safety managers. The interface eliminates ambiguity and visual friction under high cognitive load, prioritizing instantaneous data comprehension and rigorous compliance tracking.

### Design Movement & Aesthetic Approach
The design style is **Industrial Modernism**: a high-density, structured discipline driven by:
- **Crisp Structural Geometry**: Functional precision over decorative flourish. Every division aligns to a defined mechanical grid.
- **Instrument-Grade Information Hierarchy**: Immediate scanability across dense inspection telemetry, non-conformance reports (NCR), risk-based inspections (RBI), and equipment hierarchies.
- **Calibrated Operational Signatures**: Reserved, purposeful use of safety and diagnostic color standards against neutral architectural slate canvases.

## Colors

The color system is engineered for industrial environments where data density and high-contrast legibility are paramount for operational safety.

### Functional Palette Structure
- **Primary (`#0F172A`)**: Deep Navy Slate anchor. Represents structural authority, structural frames, top-level navigation, and primary data labels.
- **Secondary (`#0284C7`)**: High-Tech Industrial Cyan/Blue. Denotes interactive states, active telemetry streams, primary actions, and system-level focus. Supported by an energetic tint (`#0EA5E9`) for active highlights and hover states.
- **Tertiary (`#F59E0B`)**: Industrial Amber. Reserved for warning alerts, pending inspection statuses, non-critical observations, and scheduled recalibrations.
- **Neutral (`#64748B`)**: Precision Slate. Scales from base canvas backgrounds (`#F8FAFC`) and card surfaces (`#FFFFFF`) through structural dividers (`#E2E8F0`) to muted metric metadata (`#64748B`).

### Safety and Operational Signals
Safety signaling aligns with industrial plant standards:
- **Compliant / Safe (`#10B981`)**: Verified asset clearance, passed hydrostatic/ultrasonic testing, and nominal operating conditions.
- **Critical / NCR Failure (`#EF4444`)**: Immediate Non-Conformance Reports (NCR), out-of-spec wall thinning, pressure threshold breaches, and plant-level lockouts.
- **Surface & Boundary Standards**: All containers use crisp white (`#FFFFFF`) or off-white (`#F8FAFC`) backplates bounded by sharp border definitions (`#E2E8F0`), preventing visual bleed across complex equipment matrix screens.

## Typography

Typography prioritizes tabular alignment, legibility in ambient sunlight or industrial field conditions, and strict differentiation between prose, metrics, and machine identifiers.

### Typographic Hierarchy & Role Application
- **Headers (`Inter`)**: Set with medium-to-bold weights and tight negative tracking (`-0.02em` to `-0.01em`), maintaining high presence and authoritative clarity for unit titles, inspection modules, and plant sections.
- **Body & Data Grid (`Inter`)**: Calibrated for high-density scanning. Standard body operates at `14px` with strict `20px` line rhythm, preventing vertical collisions in tight table rows.
- **Labels & Operational Badges**: Set in uppercase or semibold title case with expansive tracking (`0.02em` to `0.04em`) to ensure quick identification of module acronyms (MAPS, ECMS, EDISON, RBI, NCR).
- **Monospace Equipment Identifiers**: Plant tag codes (e.g., `TK-104A-PRI`, `HEX-8832-B`) utilize systematic tabular figures and fixed-width spacing to prevent misreading characters during critical field cross-checks.

## Layout & Spacing

The layout is built on a tight, mathematically consistent 4px/8px modular scale engineered specifically for information-dense enterprise cockpits.

### Grid Architecture
- **Desktop (1440px and above)**: 12-column fluid grid with `16px` (`unit-base`) gutters and `24px` (`unit-lg`) outer screen margins. Allows dual-pane layouts featuring asset tree structures on the left and dense inspection telemetry grids on the right.
- **Tablet / Rugged Terminal (768px - 1023px)**: 8-column layout. Side panels collapse into off-canvas drawers or persistent utility rails, prioritizing the central data table.
- **Mobile / Field Device (below 768px)**: 4-column layout with `8px` (`unit-sm`) gutters and `16px` margins. Dense horizontal tables reflow into stacked asset cards with persistent status badges.

### Spatial Rhythm
Dense data displays (telemetry panels, pipe spool inspection schedules) utilize the compact scale (`unit-xs` to `unit-md`), maximizing data display per screen height while preserving unambiguous touch/click targets of at least 32px height for rugged industrial use.

## Elevation & Depth

To preserve the utilitarian nature of the interface, the elevation strategy minimizes heavy blurred shadows in favor of **Crisp Boundary Planes and Micro-Outlines**.

### Structural Elevation Rules
- **Level 0 (Floor Canvas)**: Background surfaces (`#F8FAFC`) sit at the baseline with zero elevation.
- **Level 1 (Inspection Cards & Data Panes)**: Pure white `#FFFFFF` surfaces enclosed by a 1px solid hairline border (`#E2E8F0`). Flat elevation with no ambient shadow during static presentation.
- **Level 2 (Popovers, Filter Menus, Hover States)**: Card lift during interaction or context overlays use a tight, non-diffuse micro-shadow: `0 2px 4px -1px rgba(15, 23, 42, 0.06), 0 4px 6px -1px rgba(15, 23, 42, 0.08)`.
- **Level 3 (Diagnostic Modals & Emergency Overlays)**: Focused dialogs for lockout procedures and critical NCR confirmations utilize a higher elevation: `0 10px 15px -3px rgba(15, 23, 42, 0.12), 0 4px 6px -4px rgba(15, 23, 42, 0.08)`, framed with a bold 1px structural boundary (`#CBD5E1`) and a 40% `#0F172A` dimmed backdrop.

## Shapes

The interface embraces a strict, architectural aesthetic defined by **Soft (0.25rem / 4px)** geometry. This restraint preserves maximum screen estate within high-density grids and evokes the physical precision of calibrated measuring instruments.

### Corner Radius System
- **Base Components (`rounded`)**: `0.25rem` (4px). Applied to inputs, buttons, table cell selections, system badges, and data tabs.
- **Panels & Containers (`rounded-lg`)**: `0.5rem` (8px). Applied to asset summary cards, sensor telemetry charts, and inspection record containers.
- **Modal Windows & Flyouts (`rounded-xl`)**: `0.75rem` (12px). Applied strictly to root modal dialogs, ensuring clean containment against backdrops.
- **Status Indicator Dots**: Fully circular (`rounded-full`) to immediately distinguish scalar points from actionable structural cards.

## Components

### 1. Buttons
- **Primary Action**: Solid `#0F172A` background, white label, 4px border radius, 36px height (desktop compact), `padding: 0 16px`. Hover state shifts to `#1E293B`. Active state applies high-tech cyan border (`#0284C7`).
- **Secondary / Operational**: Background `#FFFFFF`, 1px border `#E2E8F0`, text `#0F172A`. Hover: background `#F1F5F9`, border `#CBD5E1`.
- **Destructive / Stop Work**: Background `#EF4444`, text `#FFFFFF`. Hover: `#DC2626`. Used strictly for safety violations, inspection failure certifications, and emergency lockout triggers.

### 2. Status Badges & System Tags
- Compact tags with 2px to 4px padding, uppercase `label-sm` typography:
  - **NCR Critical**: Red background `#FEE2E2`, text `#991B1B`, border `1px solid #FCA5A5`.
  - **RBI Review Pending**: Amber background `#FEF3C7`, text `#92400E`, border `1px solid #FCD34D`.
  - **Compliant / Certified**: Emerald background `#D1FAE5`, text `#065F46`, border `1px solid #6EE7B7`.
  - **System Badges (MAPS, ECMS, EDISON)**: Slate background `#E2E8F0`, text `#1E293B`, monospace tracking for unit identification numbers.

### 3. Data Grids & Inspection Tables
- **Header Cells**: 36px height, background `#F1F5F9`, uppercase 11px semibold text `#475569`, bottom border 2px `#CBD5E1`.
- **Data Rows**: Alternating subtle striping (`#FFFFFF` to `#F8FAFC`), row height 40px for high scanability. Cell borders: hairline 1px `#F1F5F9`. Selected row: background `#F0F9FF`, left accent bar 3px solid `#0284C7`.
- **Equipment Tag Cells**: Monospaced font, bold, with copy-to-clipboard micro-action on hover.

### 4. Inputs & Calibration Fields
- Border 1px `#CBD5E1`, background `#FFFFFF`, 4px border radius. Focus ring: 2px solid `#0284C7` with 0px offset. In validation error state (e.g., thickness measurement below minimum wall allowance): border `#EF4444` with inline red micro-label.

### 5. Inspection Timeline & Asset Milestones
- Left-aligned 2px vertical rail `#CBD5E1` linking historical inspection milestones.
- Active nodes marked by a 12px solid circle color-coded to the inspection outcome (emerald for pass, amber for observation, red for NCR logged).
- Metadata cards anchored to each node display the inspector's credentials, NDT method (UT, RT, MPI), and ISO timestamp in monospaced font.

### 6. Technical Tab Navigation
- Tab bar sits on an integrated underline border 1px `#E2E8F0`.
- Active tab features a 2px bottom marker `#0284C7` with text `#0F172A` font weight 600. Inactive tabs display text `#64748B` with smooth hover transition to text `#1E293B`. Includes embedded count badges for active inspection tasks.