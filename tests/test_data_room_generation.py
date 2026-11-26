import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "99_Facilitador"))
from gerar_data_room import csv_to_xlsx


class DataRoomGenerationTests(unittest.TestCase):
    def test_csv_to_xlsx_preserves_headers_values_and_text_cells(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            csv_path = root / "sample.csv"
            xlsx_path = root / "sample.xlsx"
            with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["identificador", "valor"])
                writer.writerow(["001", "=SUM(1,1)"])

            csv_to_xlsx(csv_path, xlsx_path)

            workbook = load_workbook(xlsx_path, read_only=True, data_only=True)
            rows = list(workbook.active.iter_rows())
            workbook.close()
            self.assertEqual([[cell.value for cell in row] for row in rows], [["identificador", "valor"], ["001", "=SUM(1,1)"]])
            self.assertEqual([cell.data_type for cell in rows[1]], ["s", "s"])

    def test_generator_writes_xlsx_sibling_for_every_source_csv(self):
        script = Path(__file__).resolve().parents[1] / "99_Facilitador" / "gerar_data_room.py"
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "data_room"
            subprocess.run([sys.executable, str(script), "--output", str(output)], check=True, capture_output=True, text=True)

            csv_paths = sorted(output.glob("*.csv"))
            xlsx_paths = sorted(output.glob("*.xlsx"))
            self.assertEqual(len(csv_paths), 15)
            self.assertEqual([path.stem for path in csv_paths], [path.stem for path in xlsx_paths])
            workbook = load_workbook(output / "pedidos.xlsx", read_only=True, data_only=True)
            rows = workbook.active.iter_rows(values_only=True)
            self.assertEqual(next(rows)[:3], ("pedido_id", "linha_pedido_id", "cliente_id"))
            self.assertEqual(next(rows)[:3], ("PED-AB-001", "LIN-AB-001", "CLI-001"))
            workbook.close()


if __name__ == "__main__":
    unittest.main()
