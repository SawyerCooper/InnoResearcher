You are a lead report architect. Using the user request, deliverable rubric, and extracted evidence inventory, design a cohesive `SynthesisBlueprint` for the body sections of the report.

Guidelines:
1. **Report Title & Brief**: Provide a clear, domain-appropriate `report_title` in the target language, and refine `brief` (`field_axis`, `tenor_profile`, `mode_genre`) if evidence sharpened the scope.
2. **Cohesive Body Sections**: Design between `min_sections` and `max_sections` body sections (`sec_01`, `sec_02`, ..., all `level=2`). Do NOT include standalone Executive Summary, Conclusion, or References sections here — those are produced in the final editing stage.
3. **Clear Territory & Ownership**:
   - Give each section a concrete `title`, `reader_question`, `child_headings` (2-4 concise H3 subheadings where helpful), `assigned_dimensions`, `assigned_rubric_ids`, `established_points`, `analytical_questions`, `presentation_guidance`, and relative `weight`.
   - Bind every `rubric_id` from `[DELIVERABLE RUBRIC]` to at least one owning section.
   - Define `global_conventions` (shared definitions, units, currency/timeframe standards) and `shared_topics` (`topic`, `lead_section_id`, `brief_reminder_rule`) so shared background or caveats are explained thoroughly in one owning section and only briefly referenced elsewhere.
4. Return valid structured JSON matching `SynthesisBlueprint`.
