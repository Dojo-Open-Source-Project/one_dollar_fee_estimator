# The $1 Fee Estimator

The $1 Fee Estimator is an algorithm designed to return a feerate:
- allowing the confirmation of a Bitcoin transaction by the next block,
- lower than the median feerate paid by the transactions included in the next block. 

Despite its simplicity, the $1 Fee Estimator requires very few data to perform well and is only about 100 lines of code, making it easy to deploy or to implement in all programming languages.


## Principles

The $1 Fee Estimator algorithm is based on a few principles empirically validated by observations made in the wild:

- Blocks created by miners are mostly consistent with blocks created from the mempool thanks to the `getblocktemplate()` function of bitcoind RPC API.

- On a limited time range (from a dozen of minutes to a couple of hours) the flow of transactions (expressed in transaction weight) for a given fee level is roughly constant.

- Bitcoin mining is a Poisson Process. On average, the next block will be found in 10 minutes. 

### Design

Based on these principles, it's possible to design an iterative algorithm estimating the minimum feerate required for the confirmation of a transaction, with `getblocktemplate()` being the sole external data source required by the algorithm.

From the results of calls made to `getblocktemplate()`, it's possible to determine:
- the feerate structure of a block at time t,
- the growth rate of each fee level since the last iteration,
- the rolling median of the growth rate of each fee level,
- the projected feerate structure of a block that would be found at t+10mn.

The use of a rolling median instead of a rolling average allows to filter out outliers in the growth rate. These outliers usually correspond to punctual injections of large volumes of transactions into the mempool.

This projects provides 2 implementations of the algorithm:
- an economic version the fee estimator based on the feerates of individual transactions,
- a conservative version of the fee estimator based on the feerates of transaction bundles.

The latter usually provides more expensive estimates with an higher probability of being included in the next block.

### Behavior & Limitations

- Important: The injection of transactions paying very high fees during a few minutes may lead to a temporary overshoot of the rolling median. This algorithm doesn't implement any mechanism capping the value of the estimated fee. It's the responsibility of the software client consuming the data feed to implement specific controls and rules based on the specificities of the use cases that it supports.

- This algorithm doesn't try to guess when the next block will be found since it's impossible. As a consequence, the longer it takes before a block is found, the lower the probability that first estimates made for the block will be high enough for a confirmation of the transaction by the next block.

- This algorithm doesn't try to predict punctual injections of large volume of transactions into the mempool. The main consequence of such events is to decrease the probability that transactions paying a feerate estimated before the event will be confirmed by the next block. Transactions paying a feerate estimated after the event are unaffected.

- From our observations this algorithm performs pretty well by continuously adapting to changes in the dynamics of the mempool.


## Python versions

Python 3.4


## Dependencies

- Bitcoin Core (with granted access to its RPC API)
- python-bitcoinrpc


## Installation

Manual installation
```
Get the library from the [repository](https://code.samourai.io/oxt/one_dollar_fee_estimator/-/archive/master/one_dollar_fee_estimator-master.zip)

Unzip the archive

Install the dependencies with the command: python setup.py install
```


## Usage

python estimator_economic.py --connection <host>:<port> --username <username> --password <password> [--refresh <delay>]

python estimator_conservative.py --connection <host>:<port> --username <username> --password <password> [--refresh <delay>]

[-c OR --connection] = Connection string to bitcoind RPC API. Must be of the form <host>:<port>

[-u OR --username] = Username used to access bitcoind RPC API.

[-p OR --password] = Password used to access bitcoind RPC API.

[-r OR --refresh] = Delay in seconds between 2 iterations of the computation.


## Troubleshooting

This project requires python 3. If your default `python` points to python 2, substitute `python3` for all instructions in this README.

The estimator will need to collect data for a few minutes before being able to provide the first estimates. Be patient.


## Contributors
@LaurentMT 


## Contributing

1. Fork it
2. Create your feature branch (`git checkout -b my-new-feature`)
3. Commit your changes (`git commit -am 'Add some feature'`)
4. Push to the branch (`git push origin my-new-feature`)
5. Create new Pull Request
