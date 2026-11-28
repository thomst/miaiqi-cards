# miaiqi-cards.de
## The website for the beautiful handmade miaiqi postcards.

Check it out: [miaiqi-cards.de](https://miaiqi-cards.de)

## Email task worker

Apply migrations with `python manage.py migrate`, then run
`python manage.py qcluster` to process email tasks and scheduled retries.
The Django Q2 cluster uses the default database as its broker.
Tasks time out after five minutes and are eligible for broker redelivery after
six minutes if a worker fails to acknowledge them.
