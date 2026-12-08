from manim import *

class HelloWorld(Scene):
    def construct(self):

        title = Text(
            "Hello World!",
            font_size=72,
            color=BLUE
        )

        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
