#!/usr/bin/env python
from setuptools import setup, find_packages

setup(
    name='one_dollar_fee_estimator',
    packages=find_packages(),
    version='0.3',
    description='A python script estimating the minimum feerate required for the inclusion of a bitcoin transaction into the next block.',
    author='laurentmt',
    author_email='laurent@samourai.is',
    maintainer='laurentmt',
    url='https://code.samourai.io/oxt/one_dollar_fee_estimator',
    download_url='https://code.samourai.io/oxt/one_dollar_fee_estimator/-/archive/master/one_dollar_fee_estimator-master.zip',
    keywords=['bitcoin', 'transactions', 'fees', 'models'],
    classifiers=['Development Status :: 3 - Alpha', 'Intended Audience :: Developers', 'License :: OSI Approved :: MIT License',
                 'Natural Language :: English', 'Programming Language :: Python :: 3.4',
                 'Topic :: Security'],
    install_requires=[
        'python-bitcoinrpc'
    ]
)
