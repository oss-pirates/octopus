from pirates.models import AbstractUser


class User(AbstractUser):

    # for admin interface
    def get_username(self):
        return str(self)
