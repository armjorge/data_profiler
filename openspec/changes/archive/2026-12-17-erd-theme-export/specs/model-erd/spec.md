# Spec Delta

## ADDED Requirements

### Requirement: Bright and Dark ERD theme
The 4. Model ERD page SHALL let the user choose Bright or Dark for the diagram. The rendered Mermaid preview SHALL use that choice. SVG and PNG downloads SHALL use the same theme as the preview, including a matching background on PNG. The Data model ERD preview SHALL offer the same Bright/Dark choice for its display. Default SHALL follow the Streamlit app theme (Dark when the app is dark, Bright otherwise) until the user changes it.

#### Scenario: Choose Dark on Model ERD
- **WHEN** the user selects Dark on Model ERD
- **THEN** the iframe Mermaid diagram renders with the dark theme

#### Scenario: Choose Bright on Model ERD
- **WHEN** the user selects Bright on Model ERD
- **THEN** the iframe Mermaid diagram renders with the bright theme

#### Scenario: PNG matches Dark
- **WHEN** Dark is selected and the user downloads PNG
- **THEN** the PNG uses a dark background consistent with the dark preview

#### Scenario: SVG matches Bright
- **WHEN** Bright is selected and the user downloads SVG
- **THEN** the SVG reflects the bright Mermaid theme shown in the preview

#### Scenario: Data model preview theme
- **WHEN** the user selects Dark on the Data model ERD preview
- **THEN** that preview renders with the dark theme

#### Scenario: Default follows Streamlit
- **WHEN** the user has not changed the ERD theme and Streamlit is in dark mode
- **THEN** the ERD theme defaults to Dark
