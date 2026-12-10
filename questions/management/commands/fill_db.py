import random
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from faker import Faker
from questions.models import Profile, Tag, Question, Answer, QuestionLike, AnswerLike

fake = Faker('ru_RU')
CHUNK_SIZE = 1000

class Command(BaseCommand):
    help = 'Заполняет базу тестовыми данными'

    def add_arguments(self, parser):
        parser.add_argument('ratio', type=int, help='Коэффициент заполнения')

    def handle(self, *args, **options):
        ratio = options['ratio']
        self.stdout.write(f'Начинаю генерацию с ratio={ratio}')

        users_count = ratio
        self.stdout.write(f'Создаю {users_count} пользователей...')
        users = [
            User(username=f'user_{i}_{fake.user_name()}', email=f'user_{i}_{fake.user_name()}@example.com')
            for i in range(users_count)
        ]
        User.objects.bulk_create(users, batch_size=CHUNK_SIZE)
        users = list(User.objects.all())
        self.stdout.write(f'Всего пользователей: {len(users)}')

        self.stdout.write('Создаю профили...')
        existing_user_ids = set(Profile.objects.values_list('user_id', flat=True))
        profiles = [Profile(user=user) for user in users if user.id not in existing_user_ids]
        if profiles:
            Profile.objects.bulk_create(profiles, batch_size=CHUNK_SIZE)
        self.stdout.write(f'Создано {len(profiles)} новых профилей')

        tags_count = ratio
        self.stdout.write(f'Создаю {tags_count} тегов...')
        existing_tags = set(Tag.objects.values_list('name', flat=True))
        tags = []
        used_names = set(existing_tags)
        i = 0
        while len(tags) < tags_count:
            tag_name = fake.word()
            if tag_name not in used_names:
                tags.append(Tag(name=tag_name))
                used_names.add(tag_name)
            i += 1
            if i > tags_count * 3:
                break
        if tags:
            Tag.objects.bulk_create(tags, batch_size=CHUNK_SIZE, ignore_conflicts=True)
        tags = list(Tag.objects.all())
        self.stdout.write(f'Всего тегов: {len(tags)}')

        questions_count = ratio * 10
        self.stdout.write(f'Создаю {questions_count} вопросов...')
        questions = [
            Question(
                title=fake.sentence(nb_words=6),
                text=fake.paragraph(nb_sentences=3),
                author=random.choice(users)
            )
            for _ in range(questions_count)
        ]
        Question.objects.bulk_create(questions, batch_size=CHUNK_SIZE)
        questions = list(Question.objects.all())
        self.stdout.write(f'Всего вопросов: {len(questions)}')

        self.stdout.write('Добавляю теги к вопросам...')
        question_tags = []
        for question in questions:
            num_tags = random.randint(1, 3)
            question_tags.extend([
                Question.tags.through(question_id=question.id, tag_id=tag.id)
                for tag in random.sample(tags, min(num_tags, len(tags)))
            ])
        if question_tags:
            Question.tags.through.objects.bulk_create(question_tags, batch_size=CHUNK_SIZE, ignore_conflicts=True)
        self.stdout.write('Теги добавлены')

        answers_count = ratio * 100
        self.stdout.write(f'Создаю {answers_count} ответов...')
        answers = [
            Answer(
                question=random.choice(questions),
                author=random.choice(users),
                text=fake.paragraph(nb_sentences=2)
            )
            for _ in range(answers_count)
        ]
        Answer.objects.bulk_create(answers, batch_size=CHUNK_SIZE)
        answers = list(Answer.objects.all())
        self.stdout.write(f'Всего ответов: {len(answers)}')

        likes_count = ratio * 200
        self.stdout.write(f'Создаю {likes_count} лайков вопросов...')
        question_likes = [
            QuestionLike(user=random.choice(users), question=random.choice(questions), value=random.choice([1, -1]))
            for _ in range(likes_count)
        ]
        QuestionLike.objects.bulk_create(question_likes, batch_size=CHUNK_SIZE, ignore_conflicts=True)
        self.stdout.write(f'Создано лайков вопросов: {QuestionLike.objects.count()}')

        self.stdout.write(f'Создаю {likes_count} лайков ответов...')
        answer_likes = [
            AnswerLike(user=random.choice(users), answer=random.choice(answers), value=random.choice([1, -1]))
            for _ in range(likes_count)
        ]
        AnswerLike.objects.bulk_create(answer_likes, batch_size=CHUNK_SIZE, ignore_conflicts=True)
        self.stdout.write(f'Создано лайков ответов: {AnswerLike.objects.count()}')

        self.stdout.write(self.style.SUCCESS('База данных успешно заполнена'))
