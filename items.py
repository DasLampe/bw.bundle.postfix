# noinspection PyGlobalUndefined
global node
# noinspection PyGlobalUndefined
global repo

config = node.metadata.get('postfix')
db_config = config.get('database')

pkg_apt = {
    'postfix': {
        'installed': True,
    },
    'postfix-mysql': {
        'installed': True,
    },
}

svc_systemd = {
    'postfix': {
        'enabled': True,
        'running': True,
        'needs': [
            'pkg_apt:',
        ],
    },
}


actions = {}
files = {}
directories = {
    '/etc/postfix/sql': {
        'owner': 'postfix',
        'group': 'postfix',
        'needs': [
            'pkg_apt:postfix',
        ],
    }
}

for file in ['tls-policy.cf', 'sender-login-maps.cf', 'recipient-access.cf', 'domains.cf', 'aliases.cf', 'accounts.cf']:
    files['/etc/postfix/sql/{}'.format(file)] = {
        'source': 'etc/postfix/sql/{}'.format(file),
        'content_type': 'mako',
        'context': {
            'mysql_user': db_config.get('user'),
            'mysql_password': db_config.get('password'),
            'mysql_db': db_config.get('db'),
            'mysql_host': db_config.get('host'),
        },
        'owner': 'postfix',
        'group': 'postfix',
        'mode': '640',
        'needs': [
            'directory:/etc/postfix/sql',
            'pkg_apt:postfix',
        ]
    }

for file in ['main.cf.proto', 'master.cf.proto']:
    files[f'/etc/postfix/{file}'] = {
        'source': f'etc/postfix/{file}',
        'owner': 'postfix',
        'group': 'postfix',
        'mode': '640',
        'needs': [
            'pkg_apt:postfix',
        ],
    }

####
# Create vmail-User
####
actions['add_vmail_user'] = {
    'command': 'adduser --disabled-login --disabled-password --home /var/vmail vmail',
    'unless': 'getent passwd vmail  > /dev/null',
}

directories['/var/vmail'] = {
    'owner': 'vmail',
    'group': 'vmail',
    'mode': '0770',
    'needs': [
        'action:add_vmail_user',
    ],
}

directories['/var/vmail/mailboxes'] = {
    'owner': 'vmail',
    'group': 'vmail',
    'mode': '0770',
}

# Clean up
directories['/etc/postfix/sasl'] = {
    'purge': True,
}

# Generate Files
files['/etc/postfix/main.cf'] = {
    'source': 'etc/postfix/main.cf',
    'content_type': 'jinja2',
    'context': {
        'mynetworks': config.get('mynetworks'),
        'inet_interfaces': config.get('inet_interfaces'),
        'myhostname': config.get('myhostname'),
        'mydestination': config.get('mydestination'),
        'max_queue_lifetime': config.get('max_queue_lifetime'),
        'bounce_queue_lifetime': config.get('bounce_queue_lifetime'),
        'max_backoff_time': config.get('max_backoff_time'),
        'min_backoff_time': config.get('min_backoff_time'),
        'queue_run_delay': config.get('queue_run_delay'),
        'smtpd_tls_cert_file': config.get('ssl_cert'),
        'smtpd_tls_key_file': config.get('ssl_key'),
        'rspamd': config.get('rspamd_enabled'),
        'max_msg_size': config.get('max_msg_size'),
    },
    'triggers': [
        'svc_systemd:postfix:restart',
    ],
    'needs': [
        'pkg_apt:postfix',
    ]
}

files['/etc/postfix/master.cf'] = {
    'source': 'etc/postfix/master.cf',
    'triggers': [
        'svc_systemd:postfix:restart',
    ],
    'needs': [
        'pkg_apt:postfix',
    ]
}

files['/etc/postfix/submission_header_cleanup'] = {
    'source': 'etc/postfix/submission_header_cleanup',
    'needs': [
        'pkg_apt:postfix',
    ]
}

files['/etc/postfix/without_ptr'] = {
    'source': 'etc/postfix/without_ptr',
    'triggers': [
        'action:postmap_without_ptr',
    ],
    'needs': [
        'pkg_apt:postfix',
    ]
}

files['/etc/postfix/postscreen_access'] = {
    'source': 'etc/postfix/postscreen_access',
    'owner': 'postfix',
    'group': 'postfix',
    'needs': [
        'pkg_apt:postfix',
    ]
}

actions['postmap_without_ptr'] = {
    'command': 'postmap /etc/postfix/without_ptr',
    'triggered': True,
    'needs': [
        'pkg_apt:postfix',
    ],
}

actions['generate_aliases.db'] = {
    'command': 'newaliases',
    'needs': [
        'pkg_apt:postfix',
    ],
}
