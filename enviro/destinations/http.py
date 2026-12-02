from enviro import logging
from enviro.constants import UPLOAD_SUCCESS, UPLOAD_FAILED, UPLOAD_TIMEOUT_S
import urequests
import config

def log_destination():
  logging.info(f"> uploading cached readings to url: {config.custom_http_url}")

def upload_reading(reading):
  url = config.custom_http_url

  auth = None
  if config.custom_http_username:
    auth = (config.custom_http_username, config.custom_http_password)

  try:
    # post reading data to http endpoint. without a timeout a connection that
    # stalls (e.g. on a very weak wifi link) blocks forever
    result = urequests.post(url, auth=auth, json=reading, timeout=UPLOAD_TIMEOUT_S)
    result.close()

    if result.status_code in [200, 201, 202]:
      return UPLOAD_SUCCESS

    logging.debug(f"  - upload issue ({result.status_code} {result.reason})")
  except Exception as e:
    # OSError 110 (ETIMEDOUT) means no response within UPLOAD_TIMEOUT_S
    logging.debug(f"  - an exception occurred when uploading: {e!r}")

  return UPLOAD_FAILED
