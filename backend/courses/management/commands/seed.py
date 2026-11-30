from django.core.management.base import BaseCommand
from django.db import transaction

from assessments.models import Assessment, Question
from courses.models import Category, Course, Lesson, Module


class Command(BaseCommand):
    help = "Seed categories, courses, modules, and lessons for local development."

    def handle(self, *args, **options):
        categories_data = [
            ("Artificial Intelligence", "The foundations of machine intelligence and systems thinking."),
            ("Generative AI", "Generative models, prompting, and creative AI systems."),
            ("Machine Learning", "Classical and modern machine learning practice."),
            ("Deep Learning", "Neural networks, training, and architectures."),
            ("Prompt Engineering", "Prompt design, orchestration, and evaluation."),
            ("AI Automation", "Workflows that put AI to work automatically."),
            ("Python Programming", "Python skills for AI and automation."),
            ("Web Development", "Building AI-powered web products."),
            ("Data Science", "Data pipelines, analysis, and ML ops."),
            ("Cloud Computing", "AI workloads on cloud platforms."),
            ("Cybersecurity", "Secure AI systems and responsible AI operations."),
            ("Robotics", "AI in robotics and embodied systems."),
            ("Emerging Technologies", "Frontier AI research and future-facing tech."),
        ]

        categories = {}
        for name, blurb in categories_data:
            cat, _ = Category.objects.get_or_create(name=name, defaults={"slug": name.lower().replace(" ", "-"), "description": blurb})
            categories[name] = cat

        courses_data = [
            {
                "title": "Introduction to Artificial Intelligence",
                "slug": "introduction-to-artificial-intelligence",
                "category": categories["Artificial Intelligence"],
                "difficulty": "Beginner",
                "access": "free",
                "description": "A structured, interactive introduction to artificial intelligence, covering core concepts, learning objectives, and hands-on building.",
                "objectives": ["Understand AI fundamentals", "Build intuition for model behavior"],
                "skills": ["AI literacy", "Critical thinking"],
            },
            {
                "title": "Generative AI Fundamentals",
                "slug": "generative-ai-fundamentals",
                "category": categories["Generative AI"],
                "difficulty": "Beginner",
                "access": "free",
                "description": "Prompts, models, and building with generative systems.",
                "objectives": ["Understand generative models"],
                "skills": ["Prompting", "Generation"],
            },
            {
                "title": "Python Programming Bootcamp",
                "slug": "python-programming-bootcamp",
                "category": categories["Python Programming"],
                "difficulty": "Beginner",
                "access": "free",
                "description": "From first script to data pipelines and model training.",
                "objectives": ["Python fundamentals"],
                "skills": ["Python"],
            },
        ]

        for c in courses_data:
            course, created = Course.objects.get_or_create(
                slug=c["slug"],
                defaults={
                    "title": c["title"],
                    "category": c["category"],
                    "difficulty": c["difficulty"],
                    "access": c["access"],
                    "status": "published",
                    "description": c["description"],
                    "objectives": c["objectives"],
                    "skills": c["skills"],
                },
            )
            if created:
                modules_data = [
                    ("Module 1 · Foundations", [
                        ("What is Artificial Intelligence?", "text", 8, {}),
                        ("History and evolution of AI", "video", 12, {}),
                        ("First principles of reasoning", "interactive", 10, {}),
                    ]),
                    ("Module 2 · Building with AI", [
                        ("Your first model: hello world", "code", 15, {}),
                        ("Evaluating model outputs", "quiz", 10, {}),
                    ]),
                ]
                for m_index, (m_title, lessons) in enumerate(modules_data, start=1):
                    module = Module.objects.create(course=course, title=m_title, order=m_index)
                    for l_index, (l_title, l_type, duration, content) in enumerate(lessons, start=1):
                        Lesson.objects.create(
                            module=module,
                            title=l_title,
                            slug=f"{course.slug}-m{m_index}-l{l_index}",
                            type=l_type,
                            content=content,
                            duration_minutes=duration,
                            order=l_index,
                            is_published=True,
                        )

        # Seed assessments (quizzes) for the AI course
        ai_course = Course.objects.filter(slug="introduction-to-artificial-intelligence").first()
        if ai_course:
            assessment, created = Assessment.objects.get_or_create(
                course=ai_course,
                title="Module 1 Knowledge Check",
                defaults={
                    "description": "Check your understanding of AI fundamentals.",
                    "assessment_type": "quiz",
                    "passing_score": 70.0,
                    "time_limit_minutes": 10,
                },
            )
            if created:
                questions_data = [
                    {
                        "prompt": "What does AI stand for?",
                        "question_type": "mcq",
                        "options": ["Artificial Intelligence", "Automated Integration", "Applied Inference", "Advanced Interfaces"],
                        "correct_answer": {"value": "Artificial Intelligence"},
                        "explanation": "AI is the simulation of human intelligence in machines.",
                        "points": 1.0,
                    },
                    {
                        "prompt": "Which of these is a subset of AI?",
                        "question_type": "mcq",
                        "options": ["Machine Learning", "Database", "Spreadsheet", "Operating System"],
                        "correct_answer": {"value": "Machine Learning"},
                        "explanation": "Machine Learning is a subset of AI focused on learning from data.",
                        "points": 1.0,
                    },
                    {
                        "prompt": "True or False: AI can learn from experience.",
                        "question_type": "tf",
                        "options": ["True", "False"],
                        "correct_answer": {"value": "True"},
                        "explanation": "Learning from experience is a core characteristic of AI systems.",
                        "points": 1.0,
                    },
                ]
                for q in questions_data:
                    Question.objects.create(assessment=assessment, **q)

        self.stdout.write(self.style.SUCCESS("Seed completed."))
