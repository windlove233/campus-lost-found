"""Run the isolated classroom version using the same Flask app."""
import os


if __name__ == "__main__":
    os.environ["CAMPUS_COURSE_DEMO"] = "1"
    from run_local import main
    main()
