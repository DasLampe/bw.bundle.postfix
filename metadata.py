global repo
global node

defaults = {
    'postfix': {
        'cfg_dir': '/etc/postfix',
        'user': 'postfix',
        'group': 'postfix',

        'vmail_user': 'vmail',
        'vmail_group': 'vmail',
        'vmail_dir': '/var/vmail',

        'mynetworks': [],
        'inet_interfaces': ['all'],
        'myhostname': node.hostname,
        'mydestination': node.hostname,
        'max_queue_lifetime': '1h',
        'bounce_queue_lifetime': '1h',
        'max_backoff_time': '15m',
        'min_backoff_time': '5m',
        'queue_run_delay': '5m',
        'max_msg_size': 52428800,

        'transport_maps': [],
        'relay_domains': [],
        'local_recipient_maps': ['$virtual_mailbox_maps'],

        'ssl': {
            'lego': True,
            # 'cert': f'/etc/letsencrypt/{node.hostname}/live/fullchain.pem',
            # 'key': f'/etc/letsencrypt/{node.hostname}/live/privkey.pem',
        },

        'rspamd_enabled': node.has_bundle('rspamd'),

        'database': {
            'bw_managed': True,
            'host': 'localhost',
            'user': 'vmail',
            'password': repo.vault.password_for("mysql_{}_user_{}".format('vmail', node.name)),
            'name': 'vmail',
        }
    },
}


@metadata_reactor
def add_iptables(metadata):
    meta_tables = {}
    if node.has_bundle("iptables"):
        meta_tables += repo.libs.iptables.accept().chain('INPUT').dest_port('465').protocol('tcp')
        meta_tables += repo.libs.iptables.accept().chain('INPUT').dest_port('587').protocol('tcp')
        meta_tables += repo.libs.iptables.accept().chain('INPUT').dest_port('25').protocol('tcp')

        # Outgoing mails
        meta_tables += repo.libs.iptables.accept().chain('OUTPUT').dest_port('25').protocol('tcp')
        meta_tables += repo.libs.iptables.accept().chain('OUTPUT').dest_port('465').protocol('tcp')
    return meta_tables


@metadata_reactor
def postfix_add_mysql(metadata):
    if not node.has_bundle("mysql"):
        raise DoNotRunAgain

    if metadata.get('postfix/database/bw_managed'):
        return {
            'mysql': {
                'dbs': {
                    metadata.get('postfix/database/name'): {
                        'collation': 'utf8mb3_unicode_ci',
                        'character_set': 'utf8mb3',
                    },
                },
                'users': {
                    metadata.get('postfix/database/user'): {
                        'password': metadata.get('postfix/database/password'),
                        'allowed_hosts': ['localhost'],
                        'db_priv': {
                            metadata.get('postfix/database/name'): [
                                'Select_priv',
                                'Insert_priv',
                                'Update_priv',
                                'Delete_priv',
                                'Create_priv',
                                'Drop_priv',
                            ],
                        },
                    },
                },
            },
        }

    return {}


@metadata_reactor
def add_lego_ssl(metadata):
    if not node.has_bundle("lego"):
        raise DoNotRunAgain

    if metadata.get('postfix/ssl/lego'):
        lego_key_path = "${LEGO_CERT_KEY_PATH}"
        lego_cert_path = "${LEGO_CERT_PATH}"
        cfg_dir = metadata.get('postfix/cfg_dir')
        user = metadata.get('postfix/user')
        group = metadata.get('postfix/group')

        return {
            'postfix': {
                'ssl': {
                    'key': f'{cfg_dir}/ssl/{metadata.get('postfix/myhostname')}.key',
                    'cert': f'{cfg_dir}/ssl/{metadata.get('postfix/myhostname')}.crt',
                },
            },
            'lego': {
                'domains': {
                    metadata.get('postfix/myhostname'): {},
                },
                'renew_hooks': [f'''
                        install -o {user} -g {group} -m 0640 {lego_key_path} {cfg_dir}/ssl/
                        install -o {user} -g {group} -m 0640 {lego_cert_path} {cfg_dir}/ssl/

                        systemctl restart postfix
                    '''],
            },

        }

    return {}
