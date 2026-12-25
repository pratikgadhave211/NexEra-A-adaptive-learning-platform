import json
import time
from agents.video_agent import recommend_video_for_learner

# Demo input: Builder student who passed JSON syntax, missed JSON schema validation,
# was overconfident on the missed question, and only has 10 minutes available.
demo_input = {
    "topic_title": "Structured Data with JSON",
    "recommended_layer": "L2",
    "weak_mini_skills": ["json.validation"],
    "mistakes_hit": ["skipped_parsing_and_validation"],
    "user_dna": {
        "technicalAbility": {"conceptVsCode": "theory_strong_code_needs_practice"},
        "mentalAbility": {"paceHabit": "steady", "surenessProfile": "overconfident"},
        "learningStyle": {"bestFormat": "code_walkthrough"},
    },
    "min_minutes": 2,
    "max_minutes": 10,
}

t0 = time.time()
result = recommend_video_for_learner(**demo_input)
elapsed = round(time.time() - t0, 2)

print(f"=== Live Video Recommendation Demo ({elapsed}s) ===")
print(json.dumps(result, indent=2))
