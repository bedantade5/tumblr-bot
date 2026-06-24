from pytumblr2 import TumblrRestClient
import config

logger = config.logger


class TumblrClient:
    def __init__(self):
        self.client = TumblrRestClient(
            config.TUMBLR_CONSUMER_KEY,
            config.TUMBLR_CONSUMER_SECRET,
            config.TUMBLR_OAUTH_TOKEN,
            config.TUMBLR_OAUTH_TOKEN_SECRET,
        )
        self.blog_name = config.TUMBLR_BLOG_NAME

    def verify_credentials(self) -> bool:
        info = self.client.info()
        if "user" not in info:
            logger.error("Tumblr credential check failed: %s", info)
            return False
        logger.info("Tumblr credentials verified for user: %s", info["user"]["name"])
        return True

    def publish_post(self, body: str) -> dict:
        logger.info("Publishing post to blog: %s", self.blog_name)

        content = [{"type": "text", "text": body}]
        response = self.client.create_post(self.blog_name, content=content, state="published")

        if "id" not in response:
            logger.error("Tumblr post failed: %s", response)
            raise RuntimeError(f"Tumblr API error: {response}")

        logger.info("Post published successfully. Post ID: %s", response["id"])
        return response
