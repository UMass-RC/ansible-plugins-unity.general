class ModuleDocFragment:
    DOCUMENTATION = r"""
      requirements:
        - timeout command (coreutils)
      options:
        diff_formatter:
          description: |
            Pipe the normal diff through this shell command for better formatting.
            Iff the value is exactly "NONE", then formatting will be skipped.
          type: str
          default: NONE
          ini:
            - section: diff
              key: formatter
          env:
            - name: DIFF_FORMATTER
        diff_formatter_timeout_s:
          description: |
            Timeout for diff_formatter, in seconds.
          type: int
          default: 2
          ini:
            - section: diff
              key: formatter_timeout
          env:
            - name: DIFF_FORMATTER_TIMEOUT_S
    """
