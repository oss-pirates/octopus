import logging
import time

from django.db import connection

logger = logging.getLogger()


def execution_stats(get_response):
    def middleware(request):
        start = time.time()
        response = get_response(request)
        duration = round(time.time() - start, 2)
        num_queries = len(connection.queries)
        logger.info("finished in %ss, %s SQL queries", duration, num_queries)
        return response

    return middleware
