import unittest

from nikita import Translator, TranslationError


class TestTranslator(unittest.TestCase):

    def test_simple_consts(self):
        code = """
            let timeout = 30
            let retries = 3
        """
        t = Translator()
        t.parse(code)

        self.assertEqual(t.consts["timeout"], 30)
        self.assertEqual(t.consts["retries"], 3)

    def test_array_parsing(self):
        code = """
            let ports = { 80. 443. 33. }
        """
        t = Translator()
        t.parse(code)

        self.assertEqual(t.consts["ports"], [80, 443, 33])

    def test_const_expression_add(self):
        code = """
            let base = 10
            let x = $ base + 5 $
        """
        t = Translator()
        t.parse(code)

        self.assertEqual(t.consts["x"], 15)

    def test_const_expression_sub(self):
        code = """
            let a = 20
            let b = $ a - 7 $
        """
        t = Translator()
        t.parse(code)

        self.assertEqual(t.consts["b"], 13)

    def test_pow_function(self):
        code = """
            let r = $ pow(2, 5) $
        """
        t = Translator()
        t.parse(code)

        self.assertEqual(t.consts["r"], 32)

    def test_min_function(self):
        code = """
            let m = $ min(5, 2, 17) $
        """
        t = Translator()
        t.parse(code)

        self.assertEqual(t.consts["m"], 2)

    def test_nested_expression(self):
        code = """
            let x = 4
            let y = $ pow(x + 1, min(3, 4)) $
        """
        t = Translator()
        t.parse(code)

        self.assertEqual(t.consts["y"], 125)

    def test_using_constants_inside_arrays(self):
        code = """
            let base = 10
            values = { $base+1$. $base+2$. $base+3$ }
        """
        t = Translator()
        t.parse(code)

        self.assertEqual(t.values, [11, 12, 13])

    def test_yaml_output_format(self):
        code = """
            let timeout = 30
            let retries = 3
            values = { 80. 443. 33. }
        """
        t = Translator()
        t.parse(code)
        yaml_output = t.dump_yaml()

        expected = (
            "consts:\n"
            "    timeout: 30\n"
            "    retries: 3\n"
            "values:\n"
            "    - 80\n"
            "    - 443\n"
            "    - 33\n"
        )

        # remove trailing spaces and compare lines
        self.assertEqual(
            [line.rstrip() for line in yaml_output.splitlines()],
            [line.rstrip() for line in expected.splitlines()],
        )

    def test_syntax_error_unknown_token(self):
        code = "let = 123"

        t = Translator()
        with self.assertRaises(TranslationError):
            t.parse(code)

    def test_error_undefined_const(self):
        code = """
            let x = $ y + 1 $
        """
        t = Translator()

        with self.assertRaises(TranslationError):
            t.parse(code)

    def test_error_invalid_array(self):
        code = """
            let arr = { 10 20 }
        """  # нет точек-разделителей => ошибка

        t = Translator()

        with self.assertRaises(TranslationError):
            t.parse(code)


if __name__ == "__main__":
    unittest.main()
