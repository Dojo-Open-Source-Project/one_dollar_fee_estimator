import sys
import getopt
import time
import math
import copy
import statistics
from collections import defaultdict
from bitcoinrpc.authproxy import AuthServiceProxy


'''
Class implemeting a ring buffer
'''
class RingBuffer:

  def __init__(self, size_max):
    self.max = size_max
    self.data = []
    self.cur = 0

  def append(self, x):
    if len(self.data) < self.max:
      self.data.append(x)
    else:
      self.data[self.cur] = x
    self.cur = (self.cur + 1) % self.max

  def get(self):
    return self.data[self.cur:]+self.data[:self.cur]


'''
Build a hashmap of transactions weights
'''
def get_txs_distrib(txs):
  weights = defaultdict(float)
  for i in range(0, len(txs)):
    tx_weight = txs[i]['weight']
    tx_fee = txs[i]['fee']
    tx_vsize = math.ceil(tx_weight / 4.0)
    feerate = float(tx_fee) / tx_vsize
    if feerate >= 1.0:
      bin = math.ceil(feerate)
    else:
      bin = math.ceil(feerate * 10) / 10
    weights[bin] += tx_weight
  return weights


'''
Build a hashmap of bundles weights
'''
def get_bundles_distrib(txs):
  weights = defaultdict(float)
  d_bundles = dict()

  for i in range(1, len(txs) + 1):
    for_deletion = set()
    bundle = {i} | set(txs[i-1]['depends'])
    if len(bundle) > 1:
      for k,b in d_bundles.items():
        intersection = b & bundle
        if len(intersection) > 0:
          bundle = bundle | b
          for_deletion.add(k)
    d_bundles[i] = bundle
    if len(for_deletion) > 0:
      for k in for_deletion:
        del d_bundles[k]
  
  for b in d_bundles.values():
    bundle_weight = 0
    bundle_fee = 0
    for i in b:
      bundle_weight += txs[i-1]['weight']
      bundle_fee += txs[i-1]['fee']
    bundle_vsize = math.ceil(bundle_weight / 4.0)
    feerate = float(bundle_fee) / bundle_vsize
    if feerate >= 1.0:
      bin = math.ceil(feerate)
    else:
      bin = math.ceil(feerate * 10) / 10
    weights[bin] += bundle_weight

  return weights


'''
Function estimating the min transaction fee
required for the confirmation of a transaction
by the next block
'''
def estimate_fee(rpc_options, mode, period):
  try:
    last_b_hash = None
    prev_block_ts = None
    nb_samples = math.floor(10 * 60 / period)
    delta_weights = RingBuffer(nb_samples)
    interblocks = RingBuffer(144)
    conn_string = 'http://{username}:{password}@{connection}'.format(**rpc_options)
    
    while True:
      start = time.time()
      btcd_wrapper = AuthServiceProxy(conn_string)
        
      b_hash = btcd_wrapper.getbestblockhash()
      if b_hash != last_b_hash:
        prev_weights = defaultdict(float)
        last_b_hash = b_hash
        block = btcd_wrapper.getblock(b_hash, 1)
        if block is not None:
          ts = block.get('time', 0)
          if ts > 0:
            if prev_block_ts is not None:
              delay = ts - prev_block_ts
              interblocks.append(delay)
            prev_block_ts = ts

      l_interblocks = interblocks.get()
      nb_interblocks = float(len(l_interblocks))
      avg_interblock = 600 if nb_interblocks == 0 else sum(l_interblocks) / nb_interblocks

      b_template = btcd_wrapper.getblocktemplate({
        'rules': ['segwit', 'taproot', 'csv', 'bip34', 'bip65', 'bip66']
      })
      txs = b_template['transactions']

      bundles_weights = get_bundles_distrib(txs)
      lb_feerate = min([k for k,v in bundles_weights.items() if v > 0.0])

      weights = get_txs_distrib(txs) if (mode == 'txs') else bundles_weights

      if len(prev_weights.keys()) > 0:
        l_delta_weights = delta_weights.get()
        delta = defaultdict(int)
        keys = set(weights.keys()).union(set(prev_weights.keys()))
        for k in keys:
          deltas_k = [float(w[k]) for w in l_delta_weights]
          mdn_deltas_k = 0.0 if (len(l_delta_weights) == 0) else statistics.median(deltas_k)
          d = weights[k] - prev_weights[k]
          delta[k] = d if (k >= lb_feerate and d >= 0.0) else mdn_deltas_k
        if len(l_delta_weights) > 0:
          for k in l_delta_weights[-1].keys():
            if k < lb_feerate:
              delta[k] = statistics.median([float(w[k]) for w in l_delta_weights])
        delta_weights.append(delta)

      l_delta_weights = delta_weights.get()

      keys = set()
      for d in l_delta_weights:
        keys = keys.union(set(d.keys()))
      ordered_keys = list(keys)
      ordered_keys.sort(reverse=True)

      min_fees = []
      tgt_proba = [0.5, 0.9, 0.99, 0.999]
      for p in tgt_proba:
        cmptd_weights = copy.deepcopy(weights)
        mdn_delta_weights = defaultdict(float)
        tgt_delay = math.ceil(-avg_interblock * math.log(1-p))
        for k in ordered_keys:
          mdn_delta_weights[k] = statistics.median([float(d[k]) for d in l_delta_weights])
          cmptd_weights[k] += mdn_delta_weights[k] * tgt_delay / period
        if sum(cmptd_weights.values()) < 4000000:
          min_fees.append(lb_feerate)
        else:
          weight = sum([v for k,v in weights.items() if k < lb_feerate])
          for k in ordered_keys:
            if k <= lb_feerate:
              min_fees.append(lb_feerate)
              break
            else:
              weight += cmptd_weights[k]
              if weight >= 4000000:
                min_fees.append(k)
                break

      print('Recommended fees are', min_fees)

      prev_weights = copy.deepcopy(weights)

      elapsed = round((time.time() - start), 0)
      if elapsed < period:
        sleep(period - elapsed)

  except Exception as e:
    print(e)


'''
Usage message for this module
'''  
def usage():
  sys.stdout.write('python estimator.py --connection <host>:<port> --username <username> --password <password> [--mode <mode>] [--refresh <delay>]\n');
  sys.stdout.write('\n\n[-c OR --connection] = Connection string to bitcoind RPC API. Must be of the form <host>:<port>')
  sys.stdout.write('\n\n[-u OR --username] = Username used to access bitcoind RPC API.')
  sys.stdout.write('\n\n[-p OR --password] = Password used to access bitcoind RPC API.')
  sys.stdout.write('\n\n[-m OR --mode] = Mode used for the estimate (value = txs | bundles).')
  sys.stdout.write('\n\n[-r OR --refresh] = Delay in seconds between 2 computations of the estimate.')
  sys.stdout.flush()


'''
Main
'''
if __name__ == '__main__':
  mode = 'txs'
  period = 30
  username = ''
  password = ''
  connection = ''
  argv = sys.argv[1:]

  try:                                
    opts, args = getopt.getopt(
      argv,
      'hu:p:c:m:r:',
      ['help', 'username=', 'password=', 'connection=', 'mode=', 'refresh=']
    )
  except getopt.GetoptError:          
    usage()                         
    sys.exit(2)

  for opt, arg in opts:
    if opt in ('-h', '--help'):
      usage()                     
      sys.exit()                  
    elif opt in ('-u', '--username'):
      username = arg                
    elif opt in ('-p', '--password'):
      password = arg
    elif opt in ('-c', '--connection'):
      connection = arg
    elif opt in ('-m', '--mode'):
      mode = arg
    elif opt in ('-r', '--refresh'):
      period = int(arg)

  rpc_options = {
    'username': username,
    'password': password,
    'connection': connection
  }

  estimate_fee(rpc_options, mode, period)
