from automation import Automation


def main():
    pipeline = Automation(
        raw_dir    = "data/raw",
        output_dir = "data/output",
    )
    pipeline.run_pipeline()


if __name__ == "__main__":
    main()
