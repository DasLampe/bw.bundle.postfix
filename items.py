# noinspection PyGlobalUndefined
global node
global repo

config = node.metadata.get('postfix')
db_config = config.get('database')

files = {}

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

groups = {
    config.get('group'): {},
    config.get('vmail_group'): {}
}

users = {
    config.get('user'): {
        'gid': config.get('group'),
        'home': config.get('cfg_dir'),
    },
    config.get('vmail_user'): {
        'gid': config.get('vmail_group'),
        'home': config.get('vmail_dir'),
        'shell': '/usr/sbin/nologin',
    },
}

actions = {
    'newaliases': {
        'command': 'newaliases',
        'needs': [
            'pkg_apt:postfix',
        ],
    },
    'postmap_without_ptr': {
        'command': f'postmap {config.get('cfg_dir')}/without_ptr',
        'triggered': True,
        'needs': [
            'pkg_apt:postfix',
        ],
        'triggers': [
            'svc_systemd:postfix:restart',
        ],
    },
}

directories = {
    f'{config.get('cfg_dir')}/sql': {
        'owner': config.get('user'),
        'group': config.get('group'),
        'needs': [
            'pkg_apt:postfix',
        ],
    },
    f'{config.get('cfg_dir')}/ssl': {
        'owner': config.get('user'),
        'group': config.get('group'),
        'needs': [
            'pkg_apt:postfix',
        ],
    },
    # Cleanup
    f'{config.get('cfg_dir')}/sasl': {
        'purge': True,
        'needs': [
            'pkg_apt:postfix',
        ],
    },
    f'{config.get('vmail_dir')}/mailboxes': {
        'owner': config.get('vmail_user'),
        'group': config.get('vmail_group'),
        'mode': 770,
    },
    f'{config.get('vmail_dir')}/sieve/global': {
        'owner': config.get('vmail_user'),
        'group': config.get('vmail_group'),
        'mode': 770,
    },
}

for file in ['sender-login-maps.cf', 'recipient-access.cf', 'domains.cf', 'aliases.cf', 'accounts.cf']:
    files[f'{config.get('cfg_dir')}/sql/{file}'] = {
        'source': f'etc/postfix/sql/{file}.j2',
        'content_type': 'jinja2',
        'context': {
            'mysql_user': db_config.get('user'),
            'mysql_password': db_config.get('password'),
            'mysql_db': db_config.get('name'),
            'mysql_host': db_config.get('host'),
        },
        'owner': config.get('user'),
        'group': config.get('group'),
        'mode': '640',
        'needs': [
            f'directory:{config.get('cfg_dir')}/sql',
            'pkg_apt:postfix',
        ],
        'triggers': [
            'svc_systemd:postfix:restart',
        ],
    }

# Generate Files
files[f'{config.get('cfg_dir')}/main.cf'] = {
    'source': 'etc/postfix/main.cf.j2',
    'content_type': 'jinja2',
    'context': {
        'cfg_dir': config.get('cfg_dir'),
        'mynetworks': config.get('mynetworks'),
        'inet_interfaces': config.get('inet_interfaces'),
        'myhostname': config.get('myhostname'),
        'mydestination': config.get('mydestination'),
        'max_queue_lifetime': config.get('max_queue_lifetime'),
        'bounce_queue_lifetime': config.get('bounce_queue_lifetime'),
        'max_backoff_time': config.get('max_backoff_time'),
        'min_backoff_time': config.get('min_backoff_time'),
        'queue_run_delay': config.get('queue_run_delay'),
        'ssl_cert_path': config.get('ssl').get('cert'),
        'ssl_key_path': config.get('ssl').get('key'),
        'rspamd': config.get('rspamd_enabled'),
        'max_msg_size': config.get('max_msg_size'),
        'transport_maps': config.get('transport_maps'),
        'relay_domains': config.get('relay_domains'),
        'local_recipient_maps': config.get('local_recipient_maps'),
    },
    'triggers': [
        'svc_systemd:postfix:restart',
    ],
    'needs': [
        'pkg_apt:postfix',
    ]
}

files[f'{config.get('cfg_dir')}/master.cf'] = {
    'source': 'etc/postfix/master.cf',
    'triggers': [
        'svc_systemd:postfix:restart',
    ],
    'needs': [
        'pkg_apt:postfix',
    ]
}

files[f'{config.get('cfg_dir')}/submission_header_cleanup'] = {
    'source': 'etc/postfix/submission_header_cleanup',
    'needs': [
        'pkg_apt:postfix',
    ],
    'triggers': [
        'svc_systemd:postfix:restart',
    ],
}

files[f'{config.get('cfg_dir')}/without_ptr'] = {
    'content': '\n'.join(config.get('without_ptr', [])),
    'owner': config.get('user'),
    'group': config.get('group'),
    'triggers': [
        'action:postmap_without_ptr'
    ]
}
