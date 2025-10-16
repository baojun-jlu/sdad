from django.core.management.base import BaseCommand
from surveys.models import Category, Question


class Command(BaseCommand):
    help = 'Seed initial categories and at least 20 questions'

    def handle(self, *args, **options):
        categories = [
            ('满意度', '服务满意度与体验'),
            ('产品质量', '关于产品与功能的感知'),
            ('团队协作', '组织与合作相关'),
            ('学习风格', '类似MBTI/学习偏好'),
        ]

        created_categories = {}
        for name, desc in categories:
            c, _ = Category.objects.get_or_create(name=name, defaults={'description': desc})
            created_categories[name] = c

        questions = [
            ("您对本次服务整体满意度如何？", '满意度', 'objective', 2),
            ("客服响应速度是否令您满意？", '满意度', 'objective', 2),
            ("我们产品的稳定性如何？", '产品质量', 'objective', 3),
            ("功能是否满足您的核心需求？", '产品质量', 'objective', 3),
            ("界面易用性如何？", '产品质量', 'objective', 2),
            ("Bug 出现的频率如何？", '产品质量', 'objective', 3),
            ("团队内信息共享是否顺畅？", '团队协作', 'objective', 2),
            ("跨部门合作体验如何？", '团队协作', 'objective', 3),
            ("你更偏向通过阅读还是实践学习？请说明。", '学习风格', 'subjective', 1),
            ("团队沟通中最困扰你的问题是什么？", '团队协作', 'subjective', 2),
            ("产品中最希望改进的地方是什么？", '产品质量', 'subjective', 2),
            ("愿意向朋友推荐我们的产品吗？", '满意度', 'objective', 2),
            ("你认为售后支持的专业程度如何？", '满意度', 'objective', 2),
            ("我们文档是否清晰完整？", '产品质量', 'objective', 2),
            ("使用产品过程中印象最深刻的一点（可配图）", '产品质量', 'subjective', 1),
            ("你的工作压力主要来源是什么？", '团队协作', 'subjective', 2),
            ("你更倾向独立工作还是团队合作？", '团队协作', 'objective', 1),
            ("对产品学习曲线的感受如何？", '产品质量', 'objective', 2),
            ("我们社区/群的活跃度是否足够？", '满意度', 'objective', 1),
            ("如果只能改进一项功能，你会选择什么？", '产品质量', 'subjective', 2),
            ("最喜欢的功能截图或照片上传", '产品质量', 'subjective', 1),
        ]

        created = 0
        for text, cat_name, qtype, diff in questions:
            category = created_categories.get(cat_name)
            _, was_created = Question.objects.get_or_create(
                text=text,
                defaults={
                    'category': category,
                    'question_type': qtype,
                    'difficulty': diff,
                }
            )
            if was_created:
                created += 1

        self.stdout.write(self.style.SUCCESS(f'Seed completed. Created {created} questions.'))
