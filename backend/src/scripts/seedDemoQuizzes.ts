import "dotenv/config";
import { connectDB, disconnectDB } from "../config/db.js";
import { McqQuiz, Quiz } from "../modules/quiz/quiz.model.js";

export const COURSE_ID = "agentic-ai-foundations";

interface DemoSeedQuestion {
  courseId: string;
  topicId: string;
  type: "mcq";
  question: string;
  options: string[];
  ans: number;
  timeRequiredSeconds: number;
  metadata: {
    kind: "quiz" | "scenario";
    topicTitle: string;
    layer: string;
    scenarioContext?: string;
    explanation: string;
  };
}

const DEMO_QUESTIONS: DemoSeedQuestion[] = [
  {
    courseId: COURSE_ID,
    topicId: "prompting",
    type: "mcq",
    question:
      "Which prompting technique provides 2–3 input/output pairs to enforce consistent formatting or tone?",
    options: [
      "Zero-shot prompting",
      "Few-shot prompting",
      "Token streaming",
      "Schema truncation",
    ],
    ans: 1,
    timeRequiredSeconds: 45,
    metadata: {
      kind: "quiz",
      topicTitle: "Prompt Engineering Foundations",
      layer: "L3",
      explanation:
        "Few-shot examples give the model concrete input/output pairs when formatting or tone consistency matters.",
    },
  },
  {
    courseId: COURSE_ID,
    topicId: "prompting",
    type: "mcq",
    question:
      "What should you add to the structured prompt pattern to fix this reliably?",
    options: [
      "Remove the Role line so the model stays neutral",
      "Add an explicit Constraint specifying 1 cause + 1 fix in under 40 words",
      "Switch from JSON to plain HTML",
      "Increase temperature to 1.5",
    ],
    ans: 1,
    timeRequiredSeconds: 75,
    metadata: {
      kind: "scenario",
      topicTitle: "Prompt Engineering Foundations",
      layer: "L3",
      scenarioContext:
        "Your team's code-review prompt keeps returning 300-word essays instead of a short bug summary, breaking the UI card layout.",
      explanation:
        "Explicit constraints (such as 1 cause + 1 fix in under 40 words) bound output length and structure.",
    },
  },
  {
    courseId: COURSE_ID,
    topicId: "json",
    type: "mcq",
    question: "In valid JSON, how must object keys be formatted?",
    options: [
      "Single quotes only",
      "Unquoted identifiers",
      "Double quotes",
      "Backticks",
    ],
    ans: 2,
    timeRequiredSeconds: 45,
    metadata: {
      kind: "quiz",
      topicTitle: "Structured Data with JSON",
      layer: "L1",
      explanation:
        "JSON key-value contracts require double-quoted keys mapped to valid JSON types.",
    },
  },
  {
    courseId: COURSE_ID,
    topicId: "json",
    type: "mcq",
    question:
      "Which JSON practice prevents this runtime failure before downstream logic runs?",
    options: [
      "Validate required fields and value types against a JSON schema before consuming the response",
      "Wrap the JSON string in a second JSON.stringify call",
      "Store the raw text in localStorage without parsing",
      "Allow unquoted keys in the parser",
    ],
    ans: 0,
    timeRequiredSeconds: 75,
    metadata: {
      kind: "scenario",
      topicTitle: "Structured Data with JSON",
      layer: "L1",
      scenarioContext:
        'An AI response returns { "skill": "json-basics", "confidence": "high" } instead of a numeric confidence score, and your UI progress bar crashes.',
      explanation:
        "Schema validation catches type mismatches (string vs. number) before downstream UI or app logic consumes the payload.",
    },
  },
  {
    courseId: COURSE_ID,
    topicId: "api-basics",
    type: "mcq",
    question:
      "Which HTTP status code range indicates a client-side or validation error (such as missing required fields)?",
    options: ["2xx", "3xx", "4xx", "5xx"],
    ans: 2,
    timeRequiredSeconds: 45,
    metadata: {
      kind: "quiz",
      topicTitle: "REST APIs & Request Lifecycle",
      layer: "L2",
      explanation:
        "2xx indicates success, 4xx indicates client/validation issues, and 5xx indicates server-side errors.",
    },
  },
  {
    courseId: COURSE_ID,
    topicId: "api-basics",
    type: "mcq",
    question: "What is missing from the fetch request?",
    options: [
      "The 'Content-Type': 'application/json' header",
      "Changing the HTTP method from POST to GET",
      "Appending the JSON body to the URL query string",
      "Returning a 500 status code from the client",
    ],
    ans: 0,
    timeRequiredSeconds: 75,
    metadata: {
      kind: "scenario",
      topicTitle: "REST APIs & Request Lifecycle",
      layer: "L2",
      scenarioContext:
        "Your frontend sends fetch('/api/evidence', { method: 'POST', body: JSON.stringify({ skillId: 'api-basics' }) }) without headers, and Express receives an empty req.body.",
      explanation:
        "Express's express.json() middleware only parses JSON bodies when the Content-Type: application/json header is sent.",
    },
  },
  {
    courseId: COURSE_ID,
    topicId: "tool-calling",
    type: "mcq",
    question:
      "In AI tool calling, who actually validates the arguments and executes the external function?",
    options: [
      "The language model weights directly",
      "Your application at the execution boundary",
      "The browser CSS engine",
      "The YouTube embed player",
    ],
    ans: 1,
    timeRequiredSeconds: 45,
    metadata: {
      kind: "quiz",
      topicTitle: "AI Function & Tool Calling",
      layer: "L0",
      explanation:
        "The model only proposes tool arguments; your application validates and executes the actual function.",
    },
  },
  {
    courseId: COURSE_ID,
    topicId: "tool-calling",
    type: "mcq",
    question: "What is the next step in the tool result loop?",
    options: [
      "Discard the tool output and ask the user to guess",
      "Return the structured tool output back to the model so it grounds its final explanation in real data",
      "Delete the tool's input_schema",
      "Restart the MongoDB container",
    ],
    ans: 1,
    timeRequiredSeconds: 90,
    metadata: {
      kind: "scenario",
      topicTitle: "AI Function & Tool Calling",
      layer: "L0",
      scenarioContext:
        'A model proposes calling get_skill_layer with { "skillId": "tool-calling" }. Your backend runs the function and gets { "layer": "L0" }.',
      explanation:
        "Returning the structured tool output completes the tool result loop so the model grounds its final answer in real data.",
    },
  },
];

async function seedDemoQuizzes(): Promise<void> {
  await connectDB();

  let inserted = 0;
  let updated = 0;

  for (const item of DEMO_QUESTIONS) {
    const existing = await Quiz.findOne({
      courseId: item.courseId,
      topicId: item.topicId,
      question: item.question,
    });

    if (existing) {
      await McqQuiz.updateOne(
        { _id: existing._id },
        {
          $set: {
            options: item.options,
            ans: item.ans,
            timeRequiredSeconds: item.timeRequiredSeconds,
            metadata: item.metadata,
          },
        },
      );
      updated += 1;
    } else {
      await McqQuiz.create(item);
      inserted += 1;
    }
  }

  const total = await Quiz.countDocuments({ courseId: COURSE_ID });
  console.log(
    `Seeded demo quizzes for "${COURSE_ID}": ${inserted} inserted, ${updated} updated, ${total} total.`,
  );

  await disconnectDB();
}

seedDemoQuizzes().catch(async (error: unknown) => {
  console.error("Failed to seed demo quizzes:", error);
  await disconnectDB().catch(() => undefined);
  process.exit(1);
});
