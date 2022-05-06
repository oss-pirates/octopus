import asyncio
import logging
import time

from django.db import connection
from django.utils.decorators import sync_and_async_middleware

logger = logging.getLogger()


@sync_and_async_middleware
def execution_stats(get_response):
    if asyncio.iscoroutinefunction(get_response):

        async def middleware(request):
            start = time.time()
            response = await get_response(request)
            duration = round(time.time() - start, 2)
            num_queries = len(connection.queries)
            logger.info("finished in %ss, %s SQL queries", duration, num_queries)
            return response

    else:

        def middleware(request):
            start = time.time()
            response = get_response(request)
            duration = round(time.time() - start, 2)
            num_queries = len(connection.queries)
            logger.info("finished in %ss, %s SQL queries", duration, num_queries)
            return response

    return middleware
