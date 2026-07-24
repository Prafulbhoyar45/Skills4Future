# Knowledge Sources — Final Repository Tree

**Generated:** 2026-07-23 · Reflects the normalized `server/knowledge_sources/` (source of truth only).

```
knowledge_sources/
├── README.md
├── metadata/                              # repository-level manifests (placeholders, hand-maintained)
│   ├── README.md
│   ├── source_manifest.yaml
│   ├── document_catalog.json
│   └── versions.json
└── website/                               # canonical source tree — one folder per website domain
    ├── README.md
    ├── metadata.json
    ├── home/
    │   ├── README.md
    │   ├── metadata.json
    │   ├── home_page_overview_v1.pdf
    │   └── home_page_overview_v1.manifest.json
    ├── about_program/
    │   ├── README.md
    │   └── metadata.json
    ├── need_for_program/
    │   ├── README.md
    │   └── metadata.json
    ├── learner_journey/
    │   ├── README.md
    │   └── metadata.json
    ├── statistics/
    │   ├── README.md
    │   └── metadata.json
    ├── program_partners/
    │   ├── README.md
    │   ├── metadata.json
    │   ├── program_partners_v1.pdf
    │   └── program_partners_v1.manifest.json
    ├── impact_stories/
    │   ├── README.md
    │   ├── metadata.json
    │   ├── impact_stories_v1.pdf
    │   └── impact_stories_v1.manifest.json
    ├── capstone_stories/
    │   ├── README.md
    │   ├── metadata.json
    │   ├── capstone_project_v1.pdf
    │   └── capstone_project_v1.manifest.json
    ├── faculty_development_program/
    │   ├── README.md
    │   ├── metadata.json
    │   ├── faculty_development_program_1_v1.pdf
    │   ├── faculty_development_program_1_v1.manifest.json
    │   ├── faculty_development_program_2_v1.pdf
    │   └── faculty_development_program_2_v1.manifest.json
    ├── student_development_program/
    │   ├── README.md
    │   ├── metadata.json
    │   ├── student_development_program_v1.pdf
    │   └── student_development_program_v1.manifest.json
    ├── internships/
    │   ├── README.md
    │   ├── metadata.json
    │   ├── internship_1/
    │   │   ├── README.md
    │   │   ├── metadata.json
    │   │   ├── internship_1_v1.pdf
    │   │   └── internship_1_v1.manifest.json
    │   ├── internship_2/
    │   │   ├── README.md
    │   │   ├── metadata.json
    │   │   ├── internship_2_v1.pdf
    │   │   └── internship_2_v1.manifest.json
    │   ├── internship_3/
    │   │   ├── README.md
    │   │   ├── metadata.json
    │   │   ├── internship_3_v1.pdf
    │   │   └── internship_3_v1.manifest.json
    │   ├── internship_4/            # README + metadata (awaiting source PDF)
    │   │   ├── README.md
    │   │   └── metadata.json
    │   ├── internship_5/            # README + metadata (awaiting source PDF)
    │   │   ├── README.md
    │   │   └── metadata.json
    │   └── internship_6/            # README + metadata (awaiting source PDF)
    │       ├── README.md
    │       └── metadata.json
    ├── gallery/
    │   ├── README.md
    │   └── metadata.json
    ├── events/
    │   ├── README.md
    │   └── metadata.json
    ├── contact/
    │   ├── README.md
    │   └── metadata.json
    ├── faqs/
    │   ├── README.md
    │   └── metadata.json
    └── announcements/
        ├── README.md
        └── metadata.json
```

**Legend:** every domain folder has `README.md` + `metadata.json`; every PDF has a sibling
`<name>.manifest.json`. Folders marked *awaiting source PDF* are valid placeholders (cohorts 4–6).
