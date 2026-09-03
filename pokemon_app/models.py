from django.db import models
from django.utils import timezone
from django.core import validators as val
from .validators import title_format_validate, validate_type

class Pokemon(models.Model):
    pokemon_type: str = models.CharField(
        max_length=20,
        default="Normal",
        null = False,
        blank = False,
        validators=[
            title_format_validate,
            validate_type,
        ]
    )
    
    name: str = models.CharField(
        max_length=30,
        null = False,
        blank = False,
        validators=[
            title_format_validate
        ]    
    )
    
    level: int = models.IntegerField(
        default = 5,
        null = False,
        blank = False,
        validators=[
            val.MinValueValidator(1, "must be > 0"),
            val.MaxValueValidator(100, "must be < 100")
        ]
        
    )
    
    description: str = models.TextField(
        default="Story Unknown",
        validators=[
            val.MinLengthValidator(5),
            val.MaxLengthValidator(500)
            ]
        )
    
    captured: bool = models.BooleanField(default=False)
    date_captured = models.DateTimeField(
        null=True,
        blank=True,
        default=None
    )
    
    moves = models.ManyToManyField(
        "move_app.Move",
        related_name="pokemon"
    )
    
    class Meta:
        # "Pokemon" is invariant — without this Django's admin shows "Pokemons"
        verbose_name_plural = "pokemon"

    def __str__(self):
        return f"< Pokemon | {self.name} >"
    
    def level_up(self):
        self.level += 1
        self.save()
        
    def change_captured_status(self):
        self.captured = not self.captured
        self.save()
        
    def save(self, *args, **kwargs):
        if not self.captured:
            self.date_captured = None
        elif self.date_captured is None:
            self.date_captured=timezone.now()
        super().save(*args, **kwargs)
  

        