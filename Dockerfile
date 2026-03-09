FROM php:8.3-apache

ENV APACHE_DOCUMENT_ROOT=/opt/moodle/public
ENV ENABLE_CRON=false

RUN apt-get update && apt-get install -y --no-install-recommends \
    cron \
    unzip \
    zip \
    libzip-dev \
    libicu-dev \
    libxml2-dev \
    libpng-dev \
    libjpeg62-turbo-dev \
    libfreetype6-dev \
    libcurl4-openssl-dev \
    libldap2-dev \
    && rm -rf /var/lib/apt/lists/*

RUN docker-php-ext-configure gd --with-freetype --with-jpeg && \
    docker-php-ext-install -j"$(nproc)" \
    intl \
    mysqli \
    pdo_mysql \
    soap \
    exif \
    gd \
    opcache \
    zip \
    bcmath && \
    pecl install redis && \
    docker-php-ext-enable redis

RUN a2enmod rewrite headers expires remoteip && \
    echo "ServerName localhost" >> /etc/apache2/apache2.conf

RUN sed -ri "s!/var/www/html!${APACHE_DOCUMENT_ROOT}!g" \
    /etc/apache2/sites-available/000-default.conf \
    /etc/apache2/apache2.conf

COPY php.ini /usr/local/etc/php/conf.d/zz-moodle.ini
COPY moodle/ /opt/moodle/

RUN mkdir -p /var/moodledata && \
    chown -R www-data:www-data /opt/moodle /var/moodledata

RUN echo '* * * * * www-data php /opt/moodle/admin/cli/cron.php >/dev/null 2>&1' > /etc/cron.d/moodle && \
    chmod 0644 /etc/cron.d/moodle

WORKDIR /opt/moodle

EXPOSE 80

CMD ["/bin/bash", "-c", "if [ \"$ENABLE_CRON\" = \"true\" ]; then service cron start; fi && apache2-foreground"]
