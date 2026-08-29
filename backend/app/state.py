"""Shared singletons. Placed in their own module so routers and the app
entrypoint can import them without circular imports (previously each module
imported `app.main` inside function bodies)."""

from app.feed.manager import FeedManager

manager = FeedManager()
