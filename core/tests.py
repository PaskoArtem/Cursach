import tempfile
from datetime import timedelta
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from interactions.models import Comment, Follow, Like
from messaging.models import Conversation, ConversationParticipant, Message
from notifications.models import Notification
from posts.models import Post, PostMedia
from profiles.models import Profile
from stories.models import Story

User = get_user_model()


class MygramScenarioTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory(prefix="mygram-test-media-")
        static_dir = Path(self.media_dir.name) / "staticfiles"
        static_dir.mkdir()
        self.settings_override = override_settings(MEDIA_ROOT=self.media_dir.name, STATIC_ROOT=str(static_dir))
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.addCleanup(self.media_dir.cleanup)
        self.alice = User.objects.create_user(username="alice", password="Test-pass-842!", email="alice@example.test")
        self.bob = User.objects.create_user(username="bob", password="Test-pass-842!", email="bob@example.test")
        self.post = Post.objects.create(author=self.alice, caption="Первый пост")

    def login_as(self, user=None):
        self.client.force_login(user or self.alice)

    def test_registration_creates_user_profile_and_logs_user_in(self):
        response = self.client.post(reverse("register"), {
            "username": "new_user", "email": "new@example.test",
            "password1": "Test-password-483!", "password2": "Test-password-483!",
        })
        self.assertRedirects(response, reverse("feed"))
        created = User.objects.get(username="new_user")
        self.assertTrue(created.is_authenticated)
        self.assertTrue(Profile.objects.filter(user=created).exists())

    def test_registration_rejects_case_insensitive_duplicate_username(self):
        response = self.client.post(reverse("register"), {
            "username": "ALICE", "email": "other@example.test",
            "password1": "Test-password-483!", "password2": "Test-password-483!",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "имя пользователя уже занято")
        self.assertEqual(User.objects.filter(username__iexact="alice").count(), 1)

    def test_login_and_logout(self):
        response = self.client.post(reverse("login"), {"username": "alice", "password": "Test-pass-842!"})
        self.assertRedirects(response, reverse("feed"))
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"))

    def test_profile_page_and_profile_edit(self):
        self.login_as()
        self.assertEqual(self.client.get(reverse("profile", args=["alice"])).status_code, 200)
        response = self.client.post(reverse("edit_profile"), {"display_name": "Алиса", "bio": "Тестовый профиль"})
        self.assertRedirects(response, reverse("profile", args=["alice"]))
        profile = Profile.objects.get(user=self.alice)
        self.assertEqual(profile.display_name, "Алиса")
        self.assertEqual(profile.bio, "Тестовый профиль")

    def test_post_creation_requires_caption_or_media_and_accepts_text(self):
        self.login_as()
        before = Post.objects.count()
        response = self.client.post(reverse("create_post"), {"caption": "   "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Post.objects.count(), before)
        response = self.client.post(reverse("create_post"), {"caption": "Новая публикация"})
        self.assertRedirects(response, reverse("feed"))
        self.assertTrue(Post.objects.filter(author=self.alice, caption="Новая публикация").exists())

    def test_post_upload_extension_validation_and_media_type(self):
        self.login_as()
        invalid = SimpleUploadedFile("payload.txt", b"x", content_type="text/plain")
        count = Post.objects.count()
        response = self.client.post(reverse("create_post"), {"caption": "bad file", "media": invalid})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Post.objects.count(), count)
        valid = SimpleUploadedFile("photo.JPG", b"fake-image-data", content_type="image/jpeg")
        response = self.client.post(reverse("create_post"), {"caption": "photo", "media": valid})
        self.assertRedirects(response, reverse("feed"))
        media = PostMedia.objects.get(post__caption="photo")
        self.assertEqual(media.media_type, PostMedia.IMAGE)

    def test_only_post_owner_can_delete_and_delete_requires_post(self):
        self.login_as(self.bob)
        self.assertEqual(self.client.post(reverse("delete_post", args=[self.post.pk])).status_code, 404)
        self.login_as(self.alice)
        self.assertEqual(self.client.get(reverse("delete_post", args=[self.post.pk])).status_code, 405)
        self.assertRedirects(self.client.post(reverse("delete_post", args=[self.post.pk])), reverse("profile", args=["alice"]))
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())

    def test_like_toggles_and_notifies_other_author_only(self):
        self.login_as(self.bob)
        url = reverse("toggle_like", args=[self.post.pk])
        response = self.client.post(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(response.json(), {"liked": True, "count": 1, "post_id": self.post.pk})
        self.assertTrue(Notification.objects.filter(recipient=self.alice, notification_type=Notification.LIKE).exists())
        response = self.client.post(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertFalse(response.json()["liked"])
        self.assertEqual(self.post.likes.count(), 0)
        previous_notifications = Notification.objects.filter(recipient=self.alice, notification_type=Notification.LIKE).count()
        self.login_as(self.alice)
        self.client.post(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(Notification.objects.filter(recipient=self.alice, notification_type=Notification.LIKE).count(), previous_notifications)

    def test_comment_validation_and_creation(self):
        self.login_as(self.bob)
        url = reverse("add_comment", args=[self.post.pk])
        self.assertEqual(self.client.post(url, {"text": " "}).status_code, 400)
        self.assertEqual(self.client.post(url, {"text": "x" * 1001}).status_code, 400)
        response = self.client.post(url, {"text": "Хороший пост"}, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["text"], "Хороший пост")
        self.assertTrue(Comment.objects.filter(post=self.post, user=self.bob).exists())
        self.assertTrue(Notification.objects.filter(recipient=self.alice, notification_type=Notification.COMMENT).exists())

    def test_follow_toggle_and_self_follow_is_ignored(self):
        self.login_as(self.alice)
        url = reverse("toggle_follow", args=["bob"])
        self.client.post(url)
        self.assertTrue(Follow.objects.filter(follower=self.alice, following=self.bob).exists())
        self.assertTrue(Notification.objects.filter(recipient=self.bob, notification_type=Notification.FOLLOW).exists())
        self.client.post(url)
        self.assertFalse(Follow.objects.filter(follower=self.alice, following=self.bob).exists())
        self.client.post(reverse("toggle_follow", args=["alice"]))
        self.assertFalse(Follow.objects.filter(follower=self.alice, following=self.alice).exists())

    def test_feed_and_search(self):
        self.login_as()
        self.assertEqual(self.client.get(reverse("feed")).status_code, 200)
        response = self.client.get(reverse("search"), {"q": "ALIC"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "alice")
        self.assertEqual(self.client.get(reverse("search"), {"q": "   "}).status_code, 200)

    def test_story_create_expiry_listing_and_delete(self):
        self.login_as()
        upload = SimpleUploadedFile("story.png", b"test-image", content_type="image/png")
        response = self.client.post(reverse("story_create"), {"caption": "Моя история", "media": upload})
        self.assertRedirects(response, reverse("story_list"))
        story = Story.objects.get(author=self.alice)
        self.assertTrue(story.is_active)
        self.assertLessEqual(story.expires_at, timezone.now() + timedelta(hours=24, seconds=2))
        self.assertEqual(self.client.get(reverse("story_list")).status_code, 200)
        self.login_as(self.bob)
        self.assertEqual(self.client.post(reverse("story_delete", args=[story.pk])).status_code, 404)
        self.login_as(self.alice)
        self.assertEqual(self.client.get(reverse("story_delete", args=[story.pk])).status_code, 302)
        self.assertTrue(Story.objects.filter(pk=story.pk).exists())
        self.client.post(reverse("story_delete", args=[story.pk]))
        self.assertFalse(Story.objects.filter(pk=story.pk).exists())

    def test_notification_page_marks_notifications_read_on_post(self):
        Notification.objects.create(recipient=self.alice, actor=self.bob, notification_type=Notification.FOLLOW)
        self.login_as()
        self.assertEqual(self.client.get(reverse("notifications")).status_code, 200)
        self.client.post(reverse("notifications"))
        self.assertTrue(Notification.objects.get(recipient=self.alice).is_read)

    def test_notification_page_seeds_message_notice_once(self):
        conversation = Conversation.objects.create()
        ConversationParticipant.objects.create(conversation=conversation, user=self.alice)
        ConversationParticipant.objects.create(conversation=conversation, user=self.bob)
        Message.objects.create(conversation=conversation, sender=self.bob, text="hello")
        self.login_as(self.alice)
        self.client.get(reverse("notifications"))
        self.client.get(reverse("notifications"))
        self.assertEqual(Notification.objects.filter(recipient=self.alice, notification_type=Notification.MESSAGE).count(), 1)

    def test_start_chat_is_idempotent_and_self_chat_redirects(self):
        self.login_as(self.alice)
        response = self.client.get(reverse("start_chat", args=["bob"]))
        conversation = Conversation.objects.get()
        self.assertRedirects(response, reverse("conversation", args=[conversation.pk]))
        self.assertEqual(ConversationParticipant.objects.filter(conversation=conversation).count(), 2)
        self.client.get(reverse("start_chat", args=["bob"]))
        self.assertEqual(Conversation.objects.count(), 1)
        self.assertRedirects(self.client.get(reverse("start_chat", args=["alice"])), reverse("inbox"))

    def test_conversation_requires_membership_and_marks_message_notifications_read(self):
        conversation = Conversation.objects.create()
        ConversationParticipant.objects.create(conversation=conversation, user=self.alice)
        ConversationParticipant.objects.create(conversation=conversation, user=self.bob)
        notice = Notification.objects.create(recipient=self.alice, actor=self.bob, notification_type=Notification.MESSAGE, text="hi")
        self.login_as(self.alice)
        self.assertEqual(self.client.get(reverse("conversation", args=[conversation.pk])).status_code, 200)
        notice.refresh_from_db()
        self.assertTrue(notice.is_read)
        stranger = User.objects.create_user(username="stranger", password="Test-pass-842!")
        self.login_as(stranger)
        self.assertEqual(self.client.get(reverse("conversation", args=[conversation.pk])).status_code, 404)

    def test_protected_pages_redirect_anonymous_visitors(self):
        urls = [reverse("feed"), reverse("inbox"), reverse("story_list"), reverse("notifications"), reverse("edit_profile")]
        for url in urls:
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")

