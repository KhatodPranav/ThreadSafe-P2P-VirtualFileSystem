from utils.logger import (
    log_info,
    log_warning,
    log_error
)


def main():

    log_info(
        "Logger test started."
    )

    log_info(
        "Test file operation."
    )

    log_warning(
        "Test warning."
    )

    log_error(
        "Test error."
    )

    print(
        "Logging test completed."
    )


if __name__ == "__main__":
    main()